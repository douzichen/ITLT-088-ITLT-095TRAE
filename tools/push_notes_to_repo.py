# -*- coding: utf-8 -*-
"""
归档后同步推送：把 088（或 095）的知识库笔记（.md/.canvas）与能力层文件同步进交接仓，并 git commit + push。

安全边界（硬编码，不随参数改变）：
  - 不推送 2026赢科 原始 PDF/Excel/图片/zip/docx 等二进制
  - 不推送 .meta/processed-files.json 台账、pdf-ocr-cache/tmp、*.bak*
  - 不推送 attachments 目录、.obsidian、知识库同步镜像
  - .codebuddy 默认排除；仅在显式传入 --include-codebuddy 时一次性原样同步

用法：
  python push_notes_to_repo.py --dry-run
  python push_notes_to_repo.py --message "归档：xxx"
  python push_notes_to_repo.py --include-codebuddy --message "vault: 推送 .codebuddy 备份区 985 文件（095 接手用）"
"""
import argparse
import io
import os
import shutil
import subprocess
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DEFAULT_REPO = r'd:\桌面文件\ITLT-088-ITLT-095TRAE'
DEFAULT_VAULT = r'E:\Obsidian\高新、研发费用加计扣除仓'
DEFAULT_PROJECT = r'd:\桌面文件\2026赢科'

CAP_FILES = [
    'agent.md', 'README.md', 'handoff.md', '项目任务规则.md', 'MOC总索引.md',
    '规则库架构设计决策.md', 'scan_new_files.py',
    'auto_sync_to_evault.ps1', 'copy_to_evault.bat', 'fix_obsidian_links.bat', 'touch_bridge_files.bat',
    '高新技术企业认定与研发费用加计扣除对比解析.md',
]
CAP_DIRS = ['scripts', 'docs', '规则库工程文件', '.trae']
SKIP_TOPS = {'.codebuddy', '.meta', '.obsidian', 'attachments', '.trash'}
SKIP_DIRNAMES = {'attachments', '.trash', '__pycache__'}
KEEP_EXT = {'.md', '.canvas'}


def copy_if_changed(src, dst):
    if os.path.exists(dst):
        if os.path.getsize(src) == os.path.getsize(dst):
            with open(src, 'rb') as a, open(dst, 'rb') as b:
                if a.read() == b.read():
                    return 0
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    return 1


def sync_vault(vault, repo):
    src_root = vault
    dst_root = os.path.join(repo, 'vault')
    changed = 0
    total = 0
    seen = set()
    for root, dirs, files in os.walk(src_root):
        rel_root = os.path.relpath(root, src_root)
        parts = [] if rel_root == '.' else rel_root.split(os.sep)
        if parts and parts[0] in SKIP_TOPS:
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d not in SKIP_DIRNAMES and d not in SKIP_TOPS]
        for fn in files:
            if os.path.splitext(fn)[1].lower() not in KEEP_EXT:
                continue
            rel = os.path.join(rel_root, fn) if rel_root != '.' else fn
            seen.add(os.path.normpath(rel))
            total += 1
            changed += copy_if_changed(os.path.join(root, fn), os.path.join(dst_root, rel))
    # company-registry.json 单独同步
    cr = os.path.join(src_root, '.meta', 'company-registry.json')
    if os.path.exists(cr):
        changed += copy_if_changed(cr, os.path.join(dst_root, '.meta', 'company-registry.json'))
        seen.add(os.path.normpath(os.path.join('.meta', 'company-registry.json')))
    # 删除源端已不存在的镜像文件（仅限 vault/ 内 md/canvas；.codebuddy 由独立开关管理，不在此清理）
    removed = 0
    for root, dirs, files in os.walk(dst_root):
        rel_dir = os.path.relpath(root, dst_root)
        if rel_dir == '.codebuddy' or rel_dir.startswith('.codebuddy' + os.sep):
            dirs[:] = []
            continue
        for fn in files:
            if os.path.splitext(fn)[1].lower() not in KEEP_EXT and not (fn == 'company-registry.json' and os.path.basename(root) == '.meta'):
                continue
            rel = os.path.normpath(os.path.relpath(os.path.join(root, fn), dst_root))
            if rel not in seen:
                os.remove(os.path.join(root, fn))
                removed += 1
    print('vault notes: total=%d changed=%d removed=%d' % (total, changed, removed))
    return changed + removed


def sync_codebuddy(vault, repo):
    """一次性开关：把 vault/.codebuddy 原样复制到 repo/vault/.codebuddy，保留相对路径与时间戳。"""
    src_root = os.path.join(vault, '.codebuddy')
    if not os.path.isdir(src_root):
        print('codebuddy source not found: %s' % src_root)
        return 0
    dst_root = os.path.join(repo, 'vault', '.codebuddy')
    changed = 0
    total = 0
    for root, dirs, files in os.walk(src_root):
        dirs[:] = [d for d in dirs if d != 'attachments']
        rel_root = os.path.relpath(root, src_root)
        for fn in files:
            rel = os.path.join(rel_root, fn) if rel_root != '.' else fn
            src = os.path.join(root, fn)
            dst = os.path.join(dst_root, rel)
            total += 1
            changed += copy_if_changed(src, dst)
    print('codebuddy backup: total=%d changed=%d' % (total, changed))
    return changed


def sync_project(project, repo):
    proj_dst = os.path.join(repo, 'project')
    changed = 0
    for f in CAP_FILES:
        s = os.path.join(project, f)
        if os.path.exists(s):
            changed += copy_if_changed(s, os.path.join(proj_dst, f))
    for d in CAP_DIRS:
        s = os.path.join(project, d)
        if not os.path.isdir(s):
            continue
        for root, dirs, files in os.walk(s):
            dirs[:] = [x for x in dirs if x not in ('__pycache__', '.git')]
            rel = os.path.relpath(root, project)
            for fn in files:
                if fn.endswith(('.pyc', '.pyo')):
                    continue
                changed += copy_if_changed(os.path.join(root, fn), os.path.join(proj_dst, rel, fn))
    print('project capability files changed=%d' % changed)
    return changed


def git(repo, *args):
    r = subprocess.run(['git', '-C', repo] + list(args), capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('$ git', ' '.join(args))
    if r.stdout.strip():
        print(r.stdout.strip())
    if r.returncode != 0 and r.stderr.strip():
        print(r.stderr.strip())
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=DEFAULT_REPO)
    ap.add_argument('--vault', default=DEFAULT_VAULT)
    ap.add_argument('--project', default=DEFAULT_PROJECT)
    ap.add_argument('--message', default='同步笔记：' + time.strftime('%Y-%m-%d %H:%M'))
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--no-push', action='store_true')
    ap.add_argument('--include-codebuddy', action='store_true', help='一次性：原样同步 .codebuddy 备份区（默认排除）')
    args = ap.parse_args()

    n = sync_vault(args.vault, args.repo) + sync_project(args.project, args.repo)
    if args.include_codebuddy:
        n += sync_codebuddy(args.vault, args.repo)
    if args.dry_run:
        git(args.repo, 'add', '-A')
        git(args.repo, 'status', '--short')
        print('dry-run 完成，同步改写 %d 个文件（未提交）' % n)
        return
    git(args.repo, 'add', '-A')
    staged = git(args.repo, 'diff', '--cached', '--quiet')
    if staged.returncode == 0:
        print('无变化，无需提交')
        return
    r = git(args.repo, 'commit', '-m', args.message)
    if r.returncode != 0:
        print('提交失败，终止')
        sys.exit(1)
    if not args.no_push:
        git(args.repo, 'push', 'origin', 'main')
        git(args.repo, 'status', '-sb')
        head = git(args.repo, 'rev-parse', 'HEAD')
        remote = git(args.repo, 'ls-remote', 'origin', 'main')
        print('HEAD  :', head.stdout.strip())
        print('remote:', remote.stdout.strip().split('\t')[0] if remote.stdout.strip() else '(空)')


if __name__ == '__main__':
    main()
