#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SRC_RULES="$REPO_DIR/AGENTS.md"
SRC_SKILLS_DIR="$REPO_DIR/skills"
MANIFEST_NAME=".xdd-agent-flow-managed"
LEGACY_MANIFEST_NAME=".agy-dev-kit-managed"

AGENT_TABLE='pi .pi/agent/AGENTS.md .pi/agent/skills
pi-meme .pi/meme/AGENTS.md -
claude .claude/CLAUDE.md .claude/skills
codex .codex/AGENTS.md .codex/skills
antigravity .gemini/config/AGENTS.md .gemini/config/skills'

DRY_RUN=0
TARGET_HOME="${HOME:-}"
ONLY_RAW=""
ONLY_SET=0

usage() {
  cat <<EOF
Usage: ./sync.sh [options]

Sync AGENTS.md and skills/ from this repository to the global config
paths of the agents below, under <home> (\$HOME by default).

Options:
  -n, --dry-run       Preview changes without writing or deleting anything
      --only <list>   Comma-separated agents to sync:
                      $(agent_name_list) (default: all)
      --home <dir>    Target home directory (default: \$HOME)
  -h, --help          Show this help

Target paths (relative to <home>):
$(agent_target_rows)
EOF
}

die() {
  printf '[ERROR] %s\n' "$*" >&2
  exit 1
}

is_valid_agent() {
  local name
  while IFS= read -r name; do
    if [ "$name" = "$1" ]; then
      return 0
    fi
  done < <(agent_names)
  return 1
}

table_rows() {
  printf '%s\n' "$AGENT_TABLE"
}

agent_names() {
  local agent rules skills
  while IFS=$' \t' read -r agent rules skills; do
    [ -n "$agent" ] || continue
    printf '%s\n' "$agent"
  done < <(table_rows)
}

agent_name_list() {
  agent_names | paste -sd, -
}

agent_target_rows() {
  local rows agent rules skills agent_width rules_width
  rows="$(table_rows)"
  read -r agent_width rules_width < <(
    printf '%s\n' "$rows" | awk '
      {
        if (length($1) > aw) aw = length($1)
        if (length($2) > rw) rw = length($2)
      }
      END { printf "%d %d\n", aw + 2, rw + 2 }'
  )
  while IFS=$' \t' read -r agent rules skills; do
    [ -n "$agent" ] || continue
    if [ -z "$skills" ] || [ "$skills" = "-" ]; then
      printf '  %-*s%-*s (rules only)\n' "$agent_width" "$agent" "$rules_width" "$rules"
    else
      printf '  %-*s%-*s & %s\n' "$agent_width" "$agent" "$rules_width" "$rules" "$skills"
    fi
  done <<< "$rows"
}

lookup_agent() {
  local agent rules skills
  while IFS=$' \t' read -r agent rules skills; do
    if [ "$agent" = "$1" ]; then
      printf '%s\t%s\n' "$rules" "$skills"
      return 0
    fi
  done < <(table_rows)
  return 1
}

rules_relpath_for() {
  local entry
  entry="$(lookup_agent "$1")" || return 1
  printf '%s' "${entry%%$'\t'*}"
}

skills_relpath_for() {
  local entry
  entry="$(lookup_agent "$1")" || return 1
  printf '%s' "${entry#*$'\t'}"
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    -n|--dry-run)
      DRY_RUN=1
      shift
      ;;
    --only)
      [ "$#" -ge 2 ] || die "--only requires a value"
      [ -n "$(printf '%s' "$2" | tr -d '[:space:]')" ] || die "--only requires a non-empty value"
      ONLY_RAW="$2"
      ONLY_SET=1
      shift 2
      ;;
    --only=*)
      ONLY_RAW="${1#--only=}"
      [ -n "$(printf '%s' "$ONLY_RAW" | tr -d '[:space:]')" ] || die "--only requires a non-empty value"
      ONLY_SET=1
      shift
      ;;
    --home)
      [ "$#" -ge 2 ] || die "--home requires a directory"
      [ -n "$2" ] || die "--home requires a non-empty directory"
      TARGET_HOME="$2"
      shift 2
      ;;
    --home=*)
      TARGET_HOME="${1#--home=}"
      [ -n "$TARGET_HOME" ] || die "--home requires a non-empty directory"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      die "Unknown argument: $1 (run --help for usage)"
      ;;
  esac
done

[ -n "$TARGET_HOME" ] || die "Target home directory is empty"
[ -d "$TARGET_HOME" ] || die "Target home directory does not exist: $TARGET_HOME"
TARGET_HOME="$(cd -P -- "$TARGET_HOME" && pwd)"

[ -f "$SRC_RULES" ] || die "Source rules file missing: $SRC_RULES"
[ -d "$SRC_SKILLS_DIR" ] || die "Source skills directory missing: $SRC_SKILLS_DIR"
command -v rsync >/dev/null 2>&1 || die "rsync is required but not found"

AGENTS=()
if [ "$ONLY_SET" -eq 1 ]; then
  while IFS= read -r raw_item; do
    item="$(printf '%s' "$raw_item" | tr -d '[:space:]')"
    [ -n "$item" ] || continue
    is_valid_agent "$item" || die "Unknown agent '$item' (allowed: $(agent_name_list))"
    already=0
    if [ "${#AGENTS[@]}" -gt 0 ]; then
      for existing in "${AGENTS[@]}"; do
        if [ "$existing" = "$item" ]; then
          already=1
          break
        fi
      done
    fi
    if [ "$already" -eq 0 ]; then
      AGENTS+=("$item")
    fi
  done < <(printf '%s\n' "$ONLY_RAW" | tr ',' '\n')
  [ "${#AGENTS[@]}" -gt 0 ] || die "--only requires at least one valid agent"
else
  while IFS= read -r default_agent; do
    AGENTS+=("$default_agent")
  done < <(agent_names)
fi

[ "${#AGENTS[@]}" -gt 0 ] || die "No agents selected"

CURRENT_SKILLS=()
while IFS= read -r skill_dir; do
  [ -n "$skill_dir" ] || continue
  skill_name="$(basename "$skill_dir")"
  if [ -f "$skill_dir/SKILL.md" ]; then
    CURRENT_SKILLS+=("$skill_name")
  fi
done < <(find "$SRC_SKILLS_DIR" -mindepth 1 -maxdepth 1 -type d | LC_ALL=C sort)

contains_skill() {
  local target="$1"
  if [ "${#CURRENT_SKILLS[@]}" -gt 0 ]; then
    for s in "${CURRENT_SKILLS[@]}"; do
      [ "$s" = "$target" ] && return 0
    done
  fi
  return 1
}

read_manifest() {
  local manifest="$1"
  [ -f "$manifest" ] || return 0
  local line
  while IFS= read -r line || [ -n "$line" ]; do
    line="$(printf '%s' "$line" | tr -d '\r')"
    [ -n "$line" ] || continue
    printf '%s\n' "$line"
  done < "$manifest"
}

collect_retired_candidates() {
  local real_dir="$1"
  local candidates=""
  local manifest_line

  while IFS= read -r manifest_line; do
    candidates="${candidates}${manifest_line}"$'\n'
  done < <(
    read_manifest "$real_dir/$MANIFEST_NAME"
    read_manifest "$real_dir/$LEGACY_MANIFEST_NAME"
  )

  if command -v git >/dev/null 2>&1 && git -C "$REPO_DIR" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    local path name
    while IFS= read -r path; do
      [ -n "$path" ] || continue
      case "$path" in
        skills/*/SKILL.md)
          name="${path#skills/}"
          name="${name%/SKILL.md}"
          case "$name" in
            */*) ;;
            *) candidates="${candidates}${name}"$'\n' ;;
          esac
          ;;
      esac
    done < <(git -C "$REPO_DIR" log --all --diff-filter=D --name-only --pretty=format: -- 'skills/*/SKILL.md' 2>/dev/null || true)

    while IFS= read -r line; do
      [ -n "$line" ] || continue
      case "$line" in
        D\ *|\ D\ *)
          path="${line:3}"
          path="${path%\"}"
          path="${path#\"}"
          case "$path" in
            skills/*/SKILL.md)
              name="${path#skills/}"
              name="${name%/SKILL.md}"
              case "$name" in
                */*) ;;
                *) candidates="${candidates}${name}"$'\n' ;;
              esac
              ;;
          esac
          ;;
      esac
    done < <(git -C "$REPO_DIR" status --porcelain -- 'skills/' 2>/dev/null || true)
  fi

  printf '%s' "$candidates" | awk 'NF && !seen[$0]++' | LC_ALL=C sort
}

sync_rules_for() {
  local agent="$1"
  local dst="$TARGET_HOME/$(rules_relpath_for "$agent")"
  local dst_dir
  dst_dir="$(dirname "$dst")"

  if [ -L "$dst" ] && [ ! -e "$dst" ]; then
    die "Rules path for $agent is a dangling symlink: $dst"
  fi
  if [ -e "$dst" ] && [ -d "$dst" ]; then
    die "Rules path for $agent is a directory: $dst"
  fi

  if [ -e "$dst" ] && { [ "$SRC_RULES" -ef "$dst" ] || cmp -s "$SRC_RULES" "$dst"; }; then
    printf '[OK]   %-11s rules already up to date: %s\n' "$agent" "$dst"
    return 0
  fi

  if [ "$DRY_RUN" -eq 1 ]; then
    if [ -e "$dst" ]; then
      printf '[DRY]  %-11s update rules -> %s\n' "$agent" "$dst"
    else
      printf '[DRY]  %-11s create rules -> %s\n' "$agent" "$dst"
    fi
    return 0
  fi

  mkdir -p "$dst_dir"
  cp "$SRC_RULES" "$dst"
  printf '[SYNC] %-11s rules updated -> %s\n' "$agent" "$dst"
}

resolve_skills_dir() {
  local agent="$1"
  local target="$2"
  local resolved=""

  if [ -L "$target" ]; then
    if [ -d "$target" ]; then
      resolved="$(cd -P -- "$target" && pwd)"
    else
      local link_dest
      link_dest="$(readlink "$target")"
      if [ "${link_dest#/}" = "$link_dest" ]; then
        link_dest="$(dirname "$target")/$link_dest"
      fi
      if [ "$DRY_RUN" -eq 1 ]; then
        resolved="$link_dest"
      else
        mkdir -p "$link_dest"
        resolved="$(cd -P -- "$target" && pwd)"
      fi
    fi
  elif [ -e "$target" ]; then
    [ -d "$target" ] || die "Skills path for $agent exists and is not a directory: $target"
    resolved="$(cd -P -- "$target" && pwd)"
  else
    if [ "$DRY_RUN" -eq 1 ]; then
      resolved="$target"
    else
      mkdir -p "$target"
      resolved="$(cd -P -- "$target" && pwd)"
    fi
  fi

  printf '%s' "$resolved"
}

SYNCED_REAL_DIRS="|"

sync_skills_for() {
  local agent="$1"
  local rel_skills
  rel_skills="$(skills_relpath_for "$agent")"
  if [ -z "$rel_skills" ] || [ "$rel_skills" = "-" ]; then
    printf '[SKIP] %-11s skills sync disabled (rules only)\n' "$agent"
    return 0
  fi
  local target="$TARGET_HOME/$rel_skills"
  local real_dir
  real_dir="$(resolve_skills_dir "$agent" "$target")"

  case "$SYNCED_REAL_DIRS" in
    *"|$real_dir|"*)
      printf '[SKIP] %-11s skills shared (already synced): %s -> %s\n' "$agent" "$target" "$real_dir"
      return 0
      ;;
  esac
  SYNCED_REAL_DIRS="${SYNCED_REAL_DIRS}${real_dir}|"

  if [ "$target" != "$real_dir" ]; then
    printf '[INFO] %-11s skills symlink resolved: %s -> %s\n' "$agent" "$target" "$real_dir"
  fi

  if [ "${#CURRENT_SKILLS[@]}" -gt 0 ]; then
    for skill in "${CURRENT_SKILLS[@]}"; do
      local dst_skill="$real_dir/$skill"
      if [ -L "$dst_skill" ]; then
        die "Target skill path is a symlink (refusing to overwrite): $dst_skill"
      fi
      if [ "$DRY_RUN" -eq 1 ]; then
        printf '[DRY]  %-11s sync skill %-30s -> %s\n' "$agent" "$skill" "$dst_skill"
      else
        mkdir -p "$dst_skill"
        rsync -a --delete --exclude='.DS_Store' "$SRC_SKILLS_DIR/$skill/" "$dst_skill/"
        printf '[SYNC] %-11s skill %-30s -> %s\n' "$agent" "$skill" "$dst_skill"
      fi
    done
  fi

  local old_name
  while IFS= read -r old_name; do
    [ -n "$old_name" ] || continue
    if contains_skill "$old_name"; then
      continue
    fi
    if [[ ! "$old_name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]]; then
      printf '[WARN] skip invalid retired skill name: %s\n' "$old_name" >&2
      continue
    fi
    local old_path="$real_dir/$old_name"
    if [ -L "$old_path" ]; then
      printf '[WARN] skip removing symlink for retired skill: %s\n' "$old_path"
    elif [ -d "$old_path" ]; then
      if [ "$DRY_RUN" -eq 1 ]; then
        printf '[DRY]  %-11s remove retired skill -> %s\n' "$agent" "$old_path"
      else
        rm -rf "$old_path"
        printf '[CLEAN] %-10s removed retired skill -> %s\n' "$agent" "$old_path"
      fi
    fi
  done < <(collect_retired_candidates "$real_dir")

  if [ "$DRY_RUN" -eq 0 ]; then
    local manifest="$real_dir/$MANIFEST_NAME"
    if [ "${#CURRENT_SKILLS[@]}" -gt 0 ]; then
      printf '%s\n' "${CURRENT_SKILLS[@]}" > "$manifest"
    else
      : > "$manifest"
    fi
    local legacy_manifest="$real_dir/$LEGACY_MANIFEST_NAME"
    if [ -f "$legacy_manifest" ]; then
      rm -f "$legacy_manifest"
      printf '[INFO] %-11s removed legacy manifest: %s\n' "$agent" "$legacy_manifest"
    fi
  fi
}

if [ "$DRY_RUN" -eq 1 ]; then
  printf '=== Dry run: target home %s ===\n' "$TARGET_HOME"
else
  printf '=== Syncing to target home %s ===\n' "$TARGET_HOME"
fi

for agent in "${AGENTS[@]}"; do
  sync_rules_for "$agent"
done

for agent in "${AGENTS[@]}"; do
  sync_skills_for "$agent"
done
