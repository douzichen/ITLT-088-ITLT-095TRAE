# -*- coding: utf-8 -*-
"""
095 路径适配工具：把 088 的绝对路径（总仓 / 项目目录）改写为 095 的实际路径。

改写范围：
  1) 三个入口脚本的默认路径字面量（audit_obsidian_wiki.py / build_obsidian_wiki.py / scan_new_files.py）
  2) 台账 processed-files.json 中 path / vault_path 等字符串字段的路径前缀
  3) 生成 .meta/path-map.json 记录映射（可回溯）

默认只预演（dry-run），加 --apply 才写入；写入前自动备份 *.bak-<时间戳>。
"""
import argparse
import io
import json
import os
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

OLD_VAULT = r'E:\Obsidian\高新、研发费用加计扣除仓'
OLD_PROJECT = r'D:\桌面文件\2026赢科'
TARGET_SCRIPTS = [
    os.path.join('scripts', 'audit_obsidian_wiki.py'),
    os.path.join('scripts', 'build_obsidian_wiki.py'),
    'scan_new_files.py',
]


def stamp():
    return time.strftime('%Y%m%d-%H%M%S')


def backup(path):
    bak = path + '.bak-' + stamp()
    with open(path, 'rb') as src, open(bak, 'wb') as dst:
        dst.write(src.read())
    return bak


def rewrite_text_file(path, old_vault, new_vault, old_project, new_project, apply):
    raw = open(path, 'rb').read()
    try:
        text = raw.decode('utf-8')
        enc = 'utf-8'
    except UnicodeDecodeError:
        text = raw.decode('gbk')
        enc = 'gbk'
    new_text = text
    n = 0
    for old, new in ((old_vault, new_vault), (old_project, new_project)):
        if old and old != new and old in new_text:
            n += new_text.count(old)
            new_text = new_text.replace(old, new)
    if n == 0:
        return 0
    if apply:
        backup(path)
        with open(path, 'w', encoding=enc, newline='') as f:
            f.write(new_text)
    return n


def rewrite_ledger(ledger_path, old_vault, new_vault, old_project, new_project, apply):
    data = json.load(open(ledger_path, encoding='utf-8'))
    files = data.get('files', data if isinstance(data, list) else [])
    changed = 0
    samples = []
    pairs = [(old_vault, new_vault), (old_project, new_project)]

    def conv(val):
        nonlocal changed
        if not isinstance(val, str):
            return val
        out = val
        for old, new in pairs:
            if old and old != new and out.startswith(old):
                out = new + out[len(old):]
        if out != val:
            changed += 1
            if len(samples) < 5:
                samples.append((val, out))
        return out

    for item in files:
        for k, v in list(item.items()):
            if isinstance(v, str):
                item[k] = conv(v)
            elif isinstance(v, list):
                item[k] = [conv(x) for x in v]
    if apply and changed:
        bak = backup(ledger_path)
        json.dump(data, open(ledger_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('ledger backup:', bak)
    return changed, samples


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--old-vault', default=OLD_VAULT)
    ap.add_argument('--old-project', default=OLD_PROJECT)
    ap.add_argument('--vault-root', required=True, help='095 的总仓路径')
    ap.add_argument('--project-root', required=True, help='095 的项目工作目录路径')
    ap.add_argument('--project-dir', default=None, help='095 项目目录（脚本所在目录，默认取 --project-root）')
    ap.add_argument('--ledger', default=None, help='台账路径（默认 <vault-root>\\.meta\\processed-files.json）')
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    new_vault = args.vault_root.rstrip('\\/')
    new_project = args.project_root.rstrip('\\/')
    project_dir = (args.project_dir or new_project).rstrip('\\/')
    ledger_path = args.ledger or os.path.join(new_vault, '.meta', 'processed-files.json')

    print('old vault  :', args.old_vault)
    print('new vault  :', new_vault)
    print('old project:', args.old_project)
    print('new project:', new_project)
    print('project dir:', project_dir)
    print('ledger     :', ledger_path)
    print('mode       :', 'APPLY' if args.apply else 'DRY-RUN (加 --apply 才写入)')

    total_script = 0
    for rel in TARGET_SCRIPTS:
        p = os.path.join(project_dir, rel)
        if not os.path.exists(p):
            print('[skip] 未找到脚本:', p)
            continue
        n = rewrite_text_file(p, args.old_vault, new_vault, args.old_project, new_project, args.apply)
        print('[script] %s 替换 %d 处' % (rel, n))
        total_script += n

    ledger_changed = 0
    if os.path.exists(ledger_path):
        ledger_changed, samples = rewrite_ledger(ledger_path, args.old_vault, new_vault, args.old_project, new_project, args.apply)
        print('[ledger] 需改写条目 %d 条' % ledger_changed)
        for a, b in samples:
            print('   ', a, '->', b)
    else:
        print('[warn] 台账不存在:', ledger_path, '（请先按 机密材料离线迁移清单.md 放入 processed-files.json）')

    if args.apply:
        map_path = os.path.join(new_vault, '.meta', 'path-map.json')
        os.makedirs(os.path.dirname(map_path), exist_ok=True)
        json.dump({
            'applied_at': time.strftime('%Y-%m-%d %H:%M:%S'),
            'old_vault': args.old_vault, 'new_vault': new_vault,
            'old_project': args.old_project, 'new_project': new_project,
            'script_replacements': total_script,
            'ledger_entries_changed': ledger_changed,
        }, open(map_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('path-map ->', map_path)
        print('完成。下一步：python "%s" 验证 audit' % os.path.join(project_dir, 'scripts', 'audit_obsidian_wiki.py'))
    else:
        print('预演结束（未写入）。确认无误后加 --apply 重跑。')


if __name__ == '__main__':
    main()
