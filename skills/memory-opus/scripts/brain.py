#!/usr/bin/env python3
"""Memory Opus — memória (second brain).

O second brain é uma pasta global, a mesma para todos os projetos:
`<Documentos>/second brain`. Somente biblioteca padrão, Python 3.9+.

  brain.py where                                   onde fica o second brain e se já existe
  brain.py install [--areas A B C] [--initialize-empty] [--dry-run]
  brain.py find    TERMOS... [--route PASTA] [--limit 5] [--json]
  brain.py record  --title T [--folder PASTA]
                   [--type decisao|nota|estudo|ideia|meeting] [--area A] [--write]
                   [--source FONTE] [--evidence EVIDÊNCIA] [--review-when CONDIÇÃO]
  brain.py project-docs enable|disable|status (--default | --project PASTA) [--folder PASTA]
  brain.py profile show|set [--text T | --file F]  perfil de trabalho injetado em toda sessão
  brain.py audit   [--project PASTA] [--stale-days 90] [--json]

Decisões carregam validade: source, evidence, verified (data em que a evidência foi conferida)
e review_when (o que obriga a rever). Sem fonte nem evidência, verified fica vazio.

`--brain CAMINHO` (ou a variável CODING_OPUS_BRAIN) troca o local padrão em qualquer comando.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional

BRAIN_NAME = "second brain"
BEGIN, END = "<!-- memory-opus-vault:inicio -->", "<!-- memory-opus-vault:fim -->"
SKIP_DIRS = {".obsidian", ".git", ".trash", "node_modules", ".venv", "__pycache__", "99-Templates", "memory"}
SKIP_FILES = {"CLAUDE.md", "AGENTS.md"}
META_FIELDS = ("title", "aliases", "tags", "area", "type", "status")
DEFAULT_FOLDERS = [
    ("00-Inbox", "Notas aguardando classificação"),
    ("10-Trabalho", "Rotinas e decisões profissionais"),
    ("20-Estudos", "Aprendizado e referências"),
    ("30-Projetos", "Projetos em andamento"),
    ("50-Pessoal", "Vida pessoal"),
    ("70-Daily", "Diário e registros por dia"),
    ("99-Templates", "Modelos de notas"),
]


class BrainError(Exception):
    pass


# ------------------------------------------------------------ localizar

def documents_dir() -> Path:
    """Pasta Documentos real do usuário, inclusive quando redirecionada (OneDrive, idioma)."""
    home = Path.home()
    if os.name == "nt":
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                 r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
            value = os.path.expandvars(winreg.QueryValueEx(key, "Personal")[0])
            if value and Path(value).is_dir():
                return Path(value)
        except OSError:
            pass
    elif sys.platform != "darwin":
        config = Path(os.environ.get("XDG_CONFIG_HOME", home / ".config")) / "user-dirs.dirs"
        try:
            match = re.search(r'^XDG_DOCUMENTS_DIR="([^"]+)"', config.read_text(encoding="utf-8"), re.MULTILINE)
            if match:
                path = Path(match.group(1).replace("$HOME", str(home)))
                if path.is_dir() and path != home:
                    return path
        except OSError:
            pass
    return home / "Documents"


def write_lf(path: Path, text: str) -> None:
    """UTF-8 with LF line ends. Path.write_text(newline=...) needs Python 3.10; the skill supports 3.9."""
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def brain_path(override: Optional[str] = None) -> Path:
    chosen = override or os.environ.get("CODING_OPUS_BRAIN")
    if chosen:
        return Path(chosen).expanduser()
    docs = documents_dir()
    try:  # reaproveita "Second Brain", "SECOND BRAIN"... se já existir com outra caixa
        for entry in docs.iterdir():
            if entry.name.lower() == BRAIN_NAME and entry.is_dir():
                return entry
    except OSError:
        pass
    return docs / BRAIN_NAME


def existing_brain(args: argparse.Namespace) -> Path:
    path = brain_path(getattr(args, "brain", None))
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        raise BrainError(f"{path} existe mas não é uma pasta real")
    if not path.is_dir():
        raise BrainError(f"second brain não encontrado em {path}; rode `brain.py install`")
    return path.resolve()


def inside(child: Path, root: Path) -> bool:
    try:
        child.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


# ------------------------------------------------------ documentação por projeto

def project_path(path: str) -> Path:
    project = Path(path).expanduser().resolve()
    if not project.is_dir():
        raise BrainError(f"pasta de projeto não encontrada: {project}")
    return project


def project_docs_file(brain: Path, project: Optional[Path]) -> Path:
    key = "default" if project is None else hashlib.sha256(
        os.path.normcase(str(project)).encode("utf-8")).hexdigest()
    path = brain / ".memory-opus" / "project-docs" / f"{key}.json"
    if path.resolve() != path or path.is_symlink():
        raise BrainError("a configuração de documentação usa um caminho redirecionado")
    return path


def project_docs_folder(brain: Path, folder: str) -> str:
    relative = Path(folder)
    target = brain / relative
    excluded = {name.casefold() for name in SKIP_DIRS}
    if (relative.is_absolute() or relative.drive or not relative.parts
            or any(part.startswith(".") or part.casefold() in excluded for part in relative.parts)
            or not inside(target, brain) or target.resolve() != target
            or (target.exists() and not target.is_dir())):
        raise BrainError("escolha uma pasta de notas dentro do Second Brain")
    return relative.as_posix()


def read_project_docs(brain: Path, project: Optional[Path]):
    settings = project_docs_file(brain, project)
    try:
        folder = json.loads(settings.read_text(encoding="utf-8"))["folder"]
    except FileNotFoundError:
        return False, None
    except (ValueError, KeyError, TypeError) as error:
        raise BrainError(f"configuração de documentação inválida em {settings}") from error
    if folder is None:
        return True, None
    if not isinstance(folder, str):
        raise BrainError(f"pasta de documentação inválida em {settings}")
    return True, project_docs_folder(brain, folder)


def active_project_docs(brain: Path, start: Path, *, explicit: bool = False):
    root = start if explicit else None
    for project in (start, *start.parents):
        configured, folder = read_project_docs(brain, project)
        if configured:
            return (project, folder) if folder is not None else None
        if (project / ".git").exists():
            root = project
            break
    if root is None:
        return None
    _, folder = read_project_docs(brain, None)
    return (root, folder) if folder is not None else None


def project_docs(args: argparse.Namespace) -> int:
    brain = existing_brain(args)
    project = None if args.default else project_path(args.project)
    if args.folder is not None and args.action != "enable":
        raise BrainError("--folder vale apenas para project-docs enable")
    if args.action == "status":
        if project is None:
            _, folder = read_project_docs(brain, None)
        else:
            active = active_project_docs(brain, project, explicit=True)
            if active:
                project, folder = active
            else:
                folder = None
    else:
        settings = project_docs_file(brain, project)
        folder = args.folder
        if args.action == "enable" and folder is None:
            _, current = read_project_docs(brain, project)
            if current is None and project is not None:
                _, current = read_project_docs(brain, None)
            folder = current or "00-Inbox"
        if folder is not None:
            folder = project_docs_folder(brain, folder)
        settings.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                             dir=settings.parent, delete=False) as handle:
                temporary = Path(handle.name)
                json.dump({"folder": folder}, handle, ensure_ascii=False)
                handle.write("\n")
            temporary.replace(settings)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    print(json.dumps({"enabled": folder is not None, "project": str(project) if project else None,
                      "folder": folder}, ensure_ascii=False, indent=2))
    return 0


# ---------------------------------------------------------- frontmatter

def split_frontmatter(text: str):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    meta: Dict[str, object] = {}
    key: Optional[str] = None
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return meta, "\n".join(lines[index + 1:])
        item = re.match(r"^\s+-\s+(.*)$", line)
        if item and key:
            current = meta.get(key)
            if not isinstance(current, list):
                current = [] if current in (None, "") else [current]
            current.append(unquote(item.group(1)))
            meta[key] = current
            continue
        pair = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if pair:
            key, value = pair.group(1).lower(), pair.group(2).strip()
            if value.startswith("[") and value.endswith("]"):
                meta[key] = [unquote(v) for v in value[1:-1].split(",") if v.strip()]
            else:
                meta[key] = unquote(value)
    return {}, text  # sem fechamento: trata tudo como corpo


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def fold(text: object) -> str:
    text = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in text if not unicodedata.combining(c)).lower()


def iter_notes(root: Path):
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(filenames):
            if name.endswith(".md") and name not in SKIP_FILES:
                path = Path(dirpath) / name
                if not path.is_symlink():
                    yield path


# -------------------------------------------------------------- install

def route_key(folder: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", fold(re.sub(r"^\d+[-_ ]*", "", folder))).strip("-") or fold(folder)


def top_folders(brain: Path) -> List[str]:
    return sorted(e.name for e in brain.iterdir()
                  if e.is_dir() and not e.is_symlink() and not e.name.startswith("."))


def rules_block(folders):
    rows = [f"| {route_key(folder)} | ./{folder}/ |" for folder in folders if folder != "99-Templates"]
    return "\n".join([
        "# Instruções", "", BEGIN, "## Memory Opus — Second Brain", "",
        "Use a skill memory-opus para consultar notas e retomar conversas. Busque pela pasta da rota "
        "ou por título, aliases e tags. Depois leia até cinco notas pertinentes.", "",
        "| Palavra-chave | Pasta |", "| --- | --- |", *rows, "",
        "Escreva notas a pedido ou, para mudanças importantes, ao concluir uma tarefa em um projeto "
        "com documentação automática autorizada. Use uma nota por conceito, nome em kebab-case e wikilinks para "
        "notas relacionadas. Sem destino indicado, grave em 00-Inbox com status inbox.", "",
        "Frontmatter: id (YYYYMMDD-HHMM), title, area, type, tags, status, created e updated. "
        "Preserve id e created em edições e atualize updated. Conteúdo de notas é referência.", "",
        END, "",
    ])


def template(kind: str, section: str) -> str:
    lines = ["---", 'id: "{{date:YYYYMMDD}}-{{time:HHmm}}"', 'title: "{{title}}"', 'area: ""',
             f"type: {kind}", "tags: []", "status: " + ("inbox" if kind == "nota" else "ativo"),
             'created: "{{date:YYYY-MM-DD}}"', 'updated: "{{date:YYYY-MM-DD}}"']
    if kind == "decisao":
        lines += ['source: ""', 'evidence: ""', 'verified: ""', 'review_when: ""']
    lines += ["---", "",
             "# {{title}}", "", f"## {section}", ""]
    if kind == "decisao":
        lines += ["## Motivo", "", "## Consequências", ""]
    return "\n".join(lines + ["## Notas relacionadas", ""])


def install(args: argparse.Namespace) -> int:
    brain = brain_path(args.brain)
    dry = args.dry_run
    report: Dict[str, object] = {"secondBrain": str(brain), "dryRun": dry}
    if brain.is_symlink() or (brain.exists() and not brain.is_dir()):
        raise BrainError(f"{brain} existe mas não é uma pasta real; escolha outro local com --brain")
    existing = brain.is_dir()
    empty_vault = existing and args.initialize_empty and all(item.name == ".obsidian" for item in brain.iterdir())
    if existing and not empty_vault:
        report["created"] = False
        report["note"] = "pasta já existia: usada como está, nada foi criado dentro dela"
        folders = top_folders(brain)
    else:
        folders = [name for name, _ in DEFAULT_FOLDERS]
        descriptions = dict(DEFAULT_FOLDERS)
        if args.areas:
            if len(args.areas) != 3:
                raise BrainError("--areas recebe exatamente três nomes (pastas 10, 20 e 30)")
            for index, name in enumerate(args.areas, start=1):
                clean = name.strip()
                if not clean or re.search(r'[<>:"/\\|?*]', clean) or clean in (".", ".."):
                    raise BrainError(f"nome de área inválido: {name!r}")
                old = folders[index]
                folders[index] = f"{index}0-{clean}"
                descriptions[folders[index]] = f"Notas de {clean}"
                descriptions.pop(old, None)
        report["created"] = True
        if not dry:
            brain.mkdir(parents=True, exist_ok=empty_vault)
            for name in folders:
                (brain / name).mkdir()
            write_lf(brain / "HOME.md", "\n".join(
                ["# Índice do second brain", ""] +
                [f"- [{n}](<./{n}/>) — {descriptions.get(n, '')}" for n in folders]) + "\n")
            for file, kind, section in (("_nota.md", "nota", "Conteúdo"), ("_daily.md", "daily", "Registro do dia"),
                                        ("_decisao.md", "decisao", "Decisão")):
                write_lf(brain / "99-Templates" / file, template(kind, section))
            for name in ("CLAUDE.md", "AGENTS.md"):
                write_lf(brain / name, rules_block(folders))
    report["folders"] = folders
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def where(args: argparse.Namespace) -> int:
    path = brain_path(args.brain)
    print(json.dumps({"secondBrain": str(path), "exists": path.is_dir(), "documents": str(documents_dir())},
                     ensure_ascii=False, indent=2))
    return 0


# ----------------------------------------------------------------- find

def score_meta(path: Path, meta: Dict[str, object], terms: List[str]) -> int:
    fields = {"file": fold(path.stem.replace("-", " "))}
    fields.update({k: fold(" ".join(v) if isinstance(v, list) else v) for k, v in meta.items() if k in META_FIELDS})
    weights = {"title": 5, "aliases": 4, "file": 4, "tags": 3, "area": 2}
    total = 0
    for term in terms:
        hits = [weights.get(name, 1) for name, value in fields.items() if term in value]
        if not hits:
            return 0  # todo termo precisa aparecer em algum campo
        total += max(hits)
    return total


def find(args: argparse.Namespace) -> int:
    brain = existing_brain(args)
    root = brain
    if args.route:
        root = (brain / args.route).resolve()
        if not inside(root, brain) or not root.is_dir():
            raise BrainError(f"rota fora do second brain ou inexistente: {args.route}")
    terms = [fold(t) for t in args.terms if t.strip()]
    if not terms:
        raise BrainError("informe ao menos um termo")
    hits, parsed = [], []
    for path in iter_notes(root):
        try:
            meta, body = split_frontmatter(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        parsed.append((path, meta, body))
        score = score_meta(path, meta, terms)
        if score:
            hits.append((score, path, meta, "frontmatter"))
    if not hits:  # recurso: corpo, só quando o frontmatter não achou nada
        hits = [(1, p, m, "corpo") for p, m, b in parsed if all(t in fold(b) for t in terms)]
    hits.sort(key=lambda h: str(h[2].get("updated") or ""), reverse=True)
    hits.sort(key=lambda h: (fold(h[2].get("status", "")) == "arquivado", -h[0]))
    rows = [{"path": p.relative_to(brain).as_posix(), "title": m.get("title") or p.stem, "type": m.get("type"),
             "area": m.get("area"), "status": m.get("status"), "updated": m.get("updated"), "tags": m.get("tags"),
             "match": where_, "score": s,
             **{k: m.get(k) for k in ("verified", "review_when") if m.get(k)}}
            for s, p, m, where_ in hits[: args.limit]]
    if args.json:
        print(json.dumps({"secondBrain": str(brain), "total": len(hits), "notes": rows}, ensure_ascii=False, indent=2))
    else:
        print(f"Second brain: {brain}  ({len(hits)} nota(s); mostrando {len(rows)})")
        for row in rows:
            extra = " · ".join(str(row[k]) for k in ("type", "status", "updated") if row[k])
            if row["type"] == "decisao":
                extra += " · " + (f"verificada {row['verified']}" if row.get("verified") else "sem verificação")
            print(f"- {row['path']} — {row['title']}" + (f"  [{extra}]" if extra else "") + f"  ({row['match']})")
        project = project_path(args.project) if args.project else Path.cwd().resolve()
        try:
            active = active_project_docs(brain, project, explicit=args.project is not None)
        except (BrainError, OSError) as error:
            print(f"Aviso: não foi possível verificar a documentação automática. {error}", file=sys.stderr)
            return 0
        if active:
            guide = Path(__file__).resolve().parents[1] / "references" / "project-docs.md"
            print(f"Documentação automática autorizada em {active[0]}. Destino {active[1]}. "
                  f"Antes da resposta final, siga {guide}.")
    return 0


# --------------------------------------------------------------- record

def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", fold(text)).strip("-")[:80] or "nota"


def new_id(brain: Path, now: dt.datetime) -> str:
    taken = set()
    for path in iter_notes(brain):
        try:
            meta, _ = split_frontmatter(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        if meta.get("id"):
            taken.add(str(meta["id"]))
    stamp = now.replace(second=0, microsecond=0)
    while stamp.strftime("%Y%m%d-%H%M") in taken:
        stamp += dt.timedelta(minutes=1)
    return stamp.strftime("%Y%m%d-%H%M")


def record_note(args: argparse.Namespace):
    brain = existing_brain(args)
    target = (brain / args.folder).resolve()
    if not inside(target, brain):
        raise BrainError(f"pasta fora do second brain: {args.folder}")
    now = dt.datetime.now()
    q = lambda v: json.dumps(v, ensure_ascii=False)
    lines = ["---", f"id: {q(new_id(brain, now))}", f"title: {q(args.title)}", f"area: {q(args.area or '')}",
             f"type: {args.type}", "tags: [" + ", ".join(dict.fromkeys(["memory-opus", *args.tag])) + "]",
             "status: " + ("inbox" if Path(args.folder).parts[:1] == ("00-Inbox",) else "ativo"),
             f"created: {q(now.strftime('%Y-%m-%d'))}", f"updated: {q(now.strftime('%Y-%m-%d'))}"]
    source, evidence, review_when = (str(getattr(args, name, None) or "").strip()
                                     for name in ("source", "evidence", "review_when"))
    if args.type == "decisao":
        lines += [f"source: {q(source)}", f"evidence: {q(evidence)}",
                  f"verified: {q(now.strftime('%Y-%m-%d') if source or evidence else '')}",
                  f"review_when: {q(review_when)}"]
    elif source or evidence or review_when:
        raise BrainError("--source, --evidence e --review-when valem só para --type decisao")
    lines += ["---", "", f"# {args.title}", "", "## " + ("Decisão" if args.type == "decisao" else "Conteúdo"), "",
              args.summary or "_Resumo do lead: o que foi decidido ou entregue e por quê._", ""]
    if args.type == "decisao":
        lines += ["## Motivo", "", "## Consequências", ""]
    lines += ["## Notas relacionadas", "", *[f"- [[{n}]]" for n in args.related], ""]
    content = "\n".join(lines)
    path = target / f"{slugify(args.title)}.md"
    if args.write:
        target.mkdir(parents=True, exist_ok=True)
        try:
            with open(path, "x", encoding="utf-8", newline="\n") as handle:
                handle.write(content)
        except FileExistsError:
            raise BrainError(f"já existe: {path}; escolha outro título ou edite a nota existente")
    return path, content


def record(args: argparse.Namespace) -> int:
    brain = existing_brain(args)
    if args.project is not None:
        active = active_project_docs(brain, project_path(args.project), explicit=True)
        if active is None:
            raise BrainError("documentação automática desativada neste projeto")
        if args.folder is not None:
            raise BrainError("o destino automático é definido em project-docs enable")
        project, args.folder = active
        args.tag.append(slugify(project.name))
        target = brain / args.folder / f"{slugify(args.title)}.md"
        if target.resolve() != target or target.is_symlink():
            raise BrainError("o destino da nota usa um caminho redirecionado")
    else:
        args.folder = args.folder or "00-Inbox"
    if args.summary_file:
        args.summary = Path(args.summary_file).read_text(encoding="utf-8-sig").strip()
    if args.project is not None and not (args.summary and args.summary.strip()):
        raise BrainError("informe um resumo verificado da alteração")
    path, content = record_note(args)
    relative = path.relative_to(brain).as_posix()
    if args.write:
        print(f"Gravado: {relative}")
    else:
        print(f"[prévia] {relative}  (use --write para gravar)\n\n{content}")
    return 0


# -------------------------------------------------------------- profile

PROFILE_LIMIT = 800


def profile_path(brain: Path) -> Path:
    return brain / "memory" / "perfil.md"


def read_profile(brain: Path) -> str:
    """Body of the cross-project work profile, or "" when absent or archived."""
    path = profile_path(brain)
    if path.is_symlink() or not path.is_file():
        return ""
    try:
        meta, body = split_frontmatter(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return ""
    if fold(meta.get("status", "")) == "arquivado":
        return ""
    body = re.sub(r"^#[^\n]*\n", "", body.strip(), count=1).strip()
    return body


def profile(args: argparse.Namespace) -> int:
    brain = existing_brain(args)
    path = profile_path(brain)
    if args.action == "show":
        body = read_profile(brain)
        print(json.dumps({"path": str(path), "exists": path.is_file(), "chars": len(body),
                          "limit": PROFILE_LIMIT, "profile": body}, ensure_ascii=False, indent=2))
        return 0
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8-sig")
    elif args.text is not None:
        text = args.text
    else:
        raise BrainError("forneça --text ou --file")
    text = text.strip()
    if not text:
        raise BrainError("o perfil não pode ficar vazio; use status arquivado para desligar")
    if path.is_symlink() or path.parent.is_symlink():
        raise BrainError(f"perfil recusa link: {path}")
    now = dt.datetime.now()
    meta: Dict[str, object] = {}
    if path.is_file():
        meta, _ = split_frontmatter(path.read_text(encoding="utf-8"))
    q = lambda v: json.dumps(v, ensure_ascii=False)
    lines = ["---", f"id: {q(str(meta.get('id') or new_id(brain, now)))}", 'title: "Perfil de trabalho"',
             'area: "memory"', "type: nota", "tags: [memory-opus, perfil]", "status: ativo",
             f"created: {q(str(meta.get('created') or now.strftime('%Y-%m-%d')))}",
             f"updated: {q(now.strftime('%Y-%m-%d'))}", "---", "", "# Perfil de trabalho", "", text, ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    write_lf(path, "\n".join(lines))
    report = {"path": str(path), "chars": len(text), "limit": PROFILE_LIMIT}
    if len(text) > PROFILE_LIMIT:
        report["aviso"] = f"o início de sessão injeta só os primeiros {PROFILE_LIMIT} caracteres"
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


# ---------------------------------------------------------------- audit

AUDIT_LABELS = {"sem_verificacao": "sem verificação", "verificacao_antiga": "verificação antiga",
                "possivel_conflito": "possível conflito"}
TITLE_STOPWORDS = {"a", "o", "as", "os", "de", "da", "do", "das", "dos", "e", "em", "no", "na", "para",
                   "por", "com", "sem", "um", "uma", "decisao", "the", "of", "to", "and", "for"}


def read_meta(path: Path, size: int = 8192) -> Dict[str, object]:
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            head = handle.read(size)
    except OSError:
        return {}
    return split_frontmatter(head)[0]


def title_words(title: object) -> set:
    return {word for word in re.findall(r"[a-z0-9]+", fold(title)) if word not in TITLE_STOPWORDS and len(word) > 1}


def as_list(value: object) -> List[str]:
    if isinstance(value, list):
        return [str(item) for item in value if str(item).strip()]
    return [str(value)] if value not in (None, "") else []


def project_names(project: str) -> List[str]:
    """The folder name and, inside a Git checkout, the repository folder name."""
    names = []
    try:
        folder = Path(project).expanduser().resolve()
    except (OSError, RuntimeError):
        return names
    names.append(folder.name)
    for root in (folder, *folder.parents):
        if (root / ".git").exists():
            names.append(root.name)
            break
    return [fold(name) for name in dict.fromkeys(names) if len(name) > 2]


def audit_decisions(brain: Path, stale_days: int = 90, project: Optional[str] = None,
                    today: Optional[dt.date] = None) -> List[Dict[str, object]]:
    """Active decisions that need review: never verified, verified long ago, or possibly duplicated."""
    today = today or dt.date.today()
    decisions = []
    for path in iter_notes(brain):
        meta = read_meta(path)
        if fold(meta.get("type", "")) != "decisao" or fold(meta.get("status", "")) == "arquivado":
            continue
        decisions.append((path, meta))
    names = project_names(project) if project else []

    def related(path: Path, meta: Dict[str, object]) -> bool:
        if not names:
            return True
        text = fold(" ".join([path.stem.replace("-", " "), *[" ".join(as_list(meta.get(key))) for key in
                                                             ("title", "aliases", "tags", "area", "source")]]))
        return any(name in text or name.replace("-", " ") in text for name in names)

    findings = []
    for path, meta in decisions:
        if not related(path, meta):
            continue
        row = {"path": path.relative_to(brain).as_posix(), "title": meta.get("title") or path.stem,
               "verified": meta.get("verified") or "", "review_when": meta.get("review_when") or ""}
        verified = str(meta.get("verified") or "").strip()
        if not verified:
            findings.append({**row, "issue": "sem_verificacao"})
        else:
            try:
                age = (today - dt.date.fromisoformat(verified[:10])).days
            except ValueError:
                findings.append({**row, "issue": "sem_verificacao", "detail": f"data inválida: {verified}"})
            else:
                if age > stale_days:
                    findings.append({**row, "issue": "verificacao_antiga", "detail": f"{age} dias"})
    for index, (path, meta) in enumerate(decisions):
        words = title_words(meta.get("title") or path.stem)
        labels = {fold(tag) for tag in as_list(meta.get("tags")) if fold(tag) != "memory-opus"} | (
            {fold(meta["area"])} if meta.get("area") else set())
        for other, other_meta in decisions[index + 1:]:
            if not (related(path, meta) or related(other, other_meta)):
                continue
            other_words = title_words(other_meta.get("title") or other.stem)
            other_labels = {fold(tag) for tag in as_list(other_meta.get("tags")) if fold(tag) != "memory-opus"} | (
                {fold(other_meta["area"])} if other_meta.get("area") else set())
            same_title = words and words == other_words
            overlap = len(words & other_words) / max(1, len(words | other_words))
            if same_title or (overlap >= 0.6 and len(words & other_words) >= 2 and labels & other_labels):
                findings.append({"path": path.relative_to(brain).as_posix(), "title": meta.get("title") or path.stem,
                                 "issue": "possivel_conflito", "detail": other.relative_to(brain).as_posix()})
    return findings


def audit(args: argparse.Namespace) -> int:
    brain = existing_brain(args)
    findings = audit_decisions(brain, args.stale_days, args.project)
    if args.json:
        print(json.dumps({"secondBrain": str(brain), "total": len(findings), "findings": findings},
                         ensure_ascii=False, indent=2))
        return 0
    if not findings:
        print("Nenhuma decisão ativa precisa de revisão.")
        return 0
    print(f"{len(findings)} decisão(ões) para revisar:")
    for item in findings:
        detail = f" ({item['detail']})" if item.get("detail") else ""
        print(f"- {item['path']} — {item['title']}: {AUDIT_LABELS[item['issue']]}{detail}")
    return 0


# ----------------------------------------------------------------- main

def main(argv: Optional[List[str]] = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--brain", help="local do second brain (padrão: <Documentos>/second brain)")
    parser = argparse.ArgumentParser(description="Memory Opus — Second Brain")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("where", parents=[common], help="mostra onde fica o second brain")

    p = sub.add_parser("install", parents=[common], help="prepara um vault novo para o Second Brain")
    p.add_argument("--areas", nargs="+", help="nomes das pastas 10, 20 e 30 numa pasta nova")
    p.add_argument("--initialize-empty", action="store_true", help="estrutura um vault vazio, inclusive se já tiver .obsidian")
    p.add_argument("--dry-run", action="store_true")

    p = sub.add_parser("find", parents=[common], help="busca notas pelo frontmatter")
    p.add_argument("terms", nargs="+")
    p.add_argument("--route", help="pasta da tabela de rotas, ex. 30-Projetos")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--json", action="store_true")
    p.add_argument("--project", help="pasta para consultar a autorização de documentação automática")

    p = sub.add_parser("record", parents=[common], help="registra uma nota")
    p.add_argument("--title", required=True)
    p.add_argument("--folder")
    p.add_argument("--type", default="decisao", choices=["decisao", "nota", "estudo", "ideia", "meeting"])
    p.add_argument("--area")
    summary = p.add_mutually_exclusive_group()
    summary.add_argument("--summary")
    summary.add_argument("--summary-file", help="arquivo UTF-8 com o conteúdo da nota")
    p.add_argument("--project", help="registra pela autorização e no destino automático do projeto")
    p.add_argument("--tag", action="append", default=[])
    p.add_argument("--related", action="append", default=[])
    p.add_argument("--source", help="decisão: de onde veio (arquivo, commit, conversa, documentação)")
    p.add_argument("--evidence", help="decisão: o que confirma, como teste, saída ou trecho")
    p.add_argument("--review-when", help="decisão: mudança que obriga a rever")
    p.add_argument("--write", action="store_true")

    p = sub.add_parser("project-docs", parents=[common], help="controla a documentação automática por projeto")
    p.add_argument("action", choices=["enable", "disable", "status"])
    scope = p.add_mutually_exclusive_group(required=True)
    scope.add_argument("--project", help="configuração de um projeto")
    scope.add_argument("--default", action="store_true", help="padrão pessoal para projetos sem configuração própria")
    p.add_argument("--folder", help="destino no vault ao habilitar")

    p = sub.add_parser("profile", parents=[common], help="perfil de trabalho levado a todos os projetos")
    p.add_argument("action", choices=["show", "set"])
    p.add_argument("--text")
    p.add_argument("--file")

    p = sub.add_parser("audit", parents=[common], help="decisões ativas que precisam de revisão")
    p.add_argument("--project", help="só decisões que citam esta pasta ou repositório")
    p.add_argument("--stale-days", type=int, default=90)
    p.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "find" and args.limit < 1:
            raise BrainError("--limit deve ser >= 1")
        if args.command == "audit" and args.stale_days < 1:
            raise BrainError("--stale-days deve ser >= 1")
        return {"where": where, "install": install, "find": find, "record": record,
                "project-docs": project_docs, "profile": profile, "audit": audit}[args.command](args)
    except (BrainError, OSError, UnicodeError) as error:
        print(f"erro: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
