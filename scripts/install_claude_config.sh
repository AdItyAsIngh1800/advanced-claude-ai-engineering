#!/usr/bin/env bash
# Install the version-controlled Claude Code configuration into .claude/.
# Source of truth lives in agents/, skills/, claude_configuration/ — edit there, re-run this.
# Usage: bash scripts/install_claude_config.sh
set -euo pipefail
cd "$(dirname "$0")/.."

mkdir -p .claude/agents .claude/skills .claude/commands

# Shared project settings (permissions + hooks). Never touches settings.local.json.
cp claude_configuration/settings/settings.json .claude/settings.json

# Agents: flatten agents/<role>/<name>.md -> .claude/agents/<name>.md
find agents -name '*.md' -exec cp {} .claude/agents/ \;

# Slash commands: commands/<name>.md -> .claude/commands/<name>.md
cp commands/*.md .claude/commands/

# Skills: flatten skills/<category>/<skill>/ -> .claude/skills/<skill>/
for dir in skills/*/*/; do
  name=$(basename "$dir")
  rm -rf ".claude/skills/$name"
  cp -R "$dir" ".claude/skills/$name"
done

# Local settings template (only if you don't have one yet)
[ -f .claude/settings.local.json ] || cp claude_configuration/settings/settings.local.example.json .claude/settings.local.json

python3 -c "import json; json.load(open('.claude/settings.json'))" && echo "settings.json valid"
echo "Agents: $(ls .claude/agents | wc -l | tr -d ' ')   Skills: $(ls .claude/skills | wc -l | tr -d ' ')   Commands: $(ls .claude/commands | wc -l | tr -d ' ')"
