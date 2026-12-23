#!/usr/bin/env bash
# Read-only worktree prune audit. Classifies every git worktree by size, merge
# state, uncommitted work, remote/PR state, and the last Codex chat indexed
# at its exact root. Emits a table sorted by size with a suggested bucket. Never
# deletes anything; deletion stays a human-gated step in the playbook.
#
# Usage: worktree-audit.sh [--offline] [-b|--base <ref>] [repo-path]
#   --offline skips fetching and PR queries. Remote ancestry stays unknown.
#   repo-path defaults to the current repo.
#   -b sets the ref the MERGED column checks against (e.g. origin/integration).
#   Without it the base is origin/HEAD, then origin/main, then origin/master.
#   origin/HEAD is the remote's default branch, not necessarily the branch PRs
#   merge into; pass -b when they differ.
set -u

base=""
offline=no
while [ $# -gt 0 ]; do
	case "$1" in
	--offline) offline=yes; shift ;;
	-b|--base) [ $# -ge 2 ] || { echo "error: $1 needs a ref" >&2; exit 2; }; base="$2"; shift 2 ;;
	-h|--help) sed -n '2,/^set -u/p' "$0" | sed '$d; s/^# \{0,1\}//'; exit 0 ;;
	-*) echo "error: unknown option: $1" >&2; exit 2 ;;
	*) break ;;
	esac
done

repo="${1:-$(git rev-parse --show-toplevel 2>/dev/null)}"
[ -z "$repo" ] && { echo "not in a git repo; pass a repo path" >&2; exit 1; }
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 1
cd "$repo" || exit 1
git rev-parse --git-dir >/dev/null 2>&1 || { echo "error: not a git repo: $repo" >&2; exit 1; }

if [ -z "$base" ]; then
	for cand in "$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null)" origin/main origin/master; do
		[ -n "$cand" ] && git rev-parse --verify --quiet "$cand^{commit}" >/dev/null && { base="$cand"; break; }
	done
	[ -z "$base" ] && { echo "error: no base ref (origin/HEAD, origin/main, origin/master all missing); pass -b <ref>" >&2; exit 1; }
	echo "warn: no -b given; MERGED checks against $base" >&2
fi

refreshed=yes
case "$base" in
origin/*)
	if [ "$offline" = yes ] || ! git fetch origin "+refs/heads/${base#origin/}:refs/remotes/$base" --quiet 2>/dev/null; then
		refreshed=no
		echo "warn: $base not refreshed; merge status unknown" >&2
	fi ;;
esac
git rev-parse --verify --quiet "$base^{commit}" >/dev/null 2>&1 || { echo "error: base ref not found: $base" >&2; exit 1; }

if date -d "@0" '+%Y-%m-%d' >/dev/null 2>&1; then
	fmt_day() { date -d "@$1" '+%Y-%m-%d'; }
else
	fmt_day() { date -r "$1" '+%Y-%m-%d'; }
fi

# PR state by branch, fetched once as [{number, state, head}] with a lowercase
# state. Origin when its CLI can read this repo's PRs, otherwise gh. Empty when
# neither can.
prs=$(mktemp)
forge=no
if [ "$offline" = no ] && git remote -v | grep -Eq '[[:space:]]((https?|ssh|git)://|[^/[:space:]]+@[^:[:space:]]+:)'; then
	forge=yes
	if command -v origin >/dev/null 2>&1 \
		&& raw=$(origin pr list --author "@me" --state all --limit 1000 \
			--json number,status,headRef 2>/dev/null); then
		printf '%s' "$raw" | jq '[.[] | {number, state: .status, head: .headRef}]' > "$prs" 2>/dev/null
	elif raw=$(gh pr list --author "@me" --state all --limit 1000 \
		--json number,state,headRefName 2>/dev/null); then
		printf '%s' "$raw" | jq '[.[] | {number, state: (.state | ascii_downcase), head: .headRefName}]' > "$prs" 2>/dev/null
	fi
fi
[ -s "$prs" ] || echo "[]" > "$prs"

# Query metadata once. A missing record cannot establish that a tree is unused.
chats=$(mktemp) || exit 1
trap 'rm -f "$prs" "$chats"' EXIT
if ! python3 -B "$script_dir/history.py" --cwd "$PWD" --local-index --worktrees --include-subagents > "$chats"; then
	: > "$chats"
	echo "warn: Codex activity unavailable; verify usage independently" >&2
fi
now=$(date +%s)

echo "# base: $base"
printf "SIZE\tAGE\tMERGED\tDIRTY\tREMOTE"
if [ "$forge" = yes ]; then printf "\tPR"; fi
printf "\tLAST_CHAT\tBUCKET\tWORKTREE\n"

main_wt=""
git worktree list --porcelain -z | while IFS= read -r -d '' field; do
	case "$field" in
		"worktree "*) wt=${field#worktree } ;;
		*) continue ;;
	esac
	if [ -z "$main_wt" ]; then main_wt="$wt"; continue; fi

	size=$(du -sh "$wt" 2>/dev/null | awk '{print $1}')
	head=$(git -C "$wt" rev-parse HEAD 2>/dev/null)
	head_ts=$(git -C "$wt" log -1 --format='%ct' HEAD 2>/dev/null || echo 0)
	age=$([ "$head_ts" -gt 0 ] 2>/dev/null && echo "$(( (now - head_ts) / 86400 ))d" || echo "?")

	# Squash-merged branches are not ancestors of the base, so PR state is the
	# real signal; merge-base only catches fast-forward/rebase merges.
	merged=unknown
	if [ "$refreshed" = yes ]; then
		git merge-base --is-ancestor "$head" "$base" 2>/dev/null
		case $? in 0) merged=YES ;; 1) merged=no ;; esac
	fi

	# Distinguish real WIP (tracked edits) from disposable untracked scratch.
	porcelain=$(git -C "$wt" status --porcelain 2>/dev/null)
	if [ -z "$porcelain" ]; then dirty=clean
	elif printf '%s\n' "$porcelain" | grep -qv '^??'; then
		dirty="wip:$(printf '%s\n' "$porcelain" | grep -cv '^??')"
	else dirty="scratch:$(printf '%s\n' "$porcelain" | grep -c '^??')"; fi

	branch=$(git -C "$wt" symbolic-ref --quiet --short HEAD 2>/dev/null || echo "")
	if [ -z "$branch" ]; then remote=detached
	elif git -C "$wt" show-ref --verify --quiet "refs/remotes/origin/$branch"; then
		[ "$(git -C "$wt" rev-parse "origin/$branch" 2>/dev/null)" = "$head" ] \
			&& remote=pushed \
			|| remote="ahead$(git -C "$wt" rev-list --count "origin/$branch..HEAD" 2>/dev/null)"
	else remote=no-remote; fi

	pr=$([ -n "$branch" ] && jq -r --arg b "$branch" \
		'.[] | select(.head==$b) | "#\(.number)/\(.state)"' "$prs" 2>/dev/null | head -1)
	[ -z "$pr" ] && pr="-"

	last="-"
	last_ts=$(jq -sr --arg path "$wt" '[.[] | select(.cwd == $path) | .updatedAt] | max // 0' "$chats")
	if [ "${last_ts:-0}" -gt 0 ]; then last=$(fmt_day "$last_ts"); fi
	recent=$([ "${last_ts:-0}" -gt 0 ] 2>/dev/null && [ $(( (now - last_ts) / 86400 )) -le 4 ] && echo yes || echo no)

	case "$dirty" in wip:*) bucket=hold-wip ;; *)
		case "$pr" in */open|*/draft) bucket=hold-open-pr ;; *)
			if [ "$recent" = yes ]; then bucket=verify-recent-chat
			elif [ "$merged" = YES ] || [ "$pr" != "-" ]; then bucket=verify-usage
			else bucket=review; fi ;;
		esac ;;
	esac

	printf "%s\t%s\t%s\t%s\t%s" "$size" "$age" "$merged" "$dirty" "$remote"
	if [ "$forge" = yes ]; then printf "\t%s" "$pr"; fi
	printf "\t%s\t%s\t%s\n" "$last" "$bucket" "$wt"
done | sort -t$'\t' -k1,1 -rh
