#!/usr/bin/env python3
"""開き方の図（カタログの姿図）を index.html に組み込む。

  python3 tools/figures/build.py          # catalog_*.json → index.html
  python3 tools/figures/build.py --check  # 書き換えずに検査だけ

catalog_<カタログ>.json は、カタログ各頁の「規格サイズ一覧」にある姿図を見て起こしたもの。
  symbols : 記号（パネル1枚の線。パネル内を0〜1とした座標）
  rows    : 窓種（index.html の types と同じ区分）ごとのパネル構成と、根拠にした頁
窓種を追加・変更したら rows にも同じ区分を足してから実行する。
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(HERE, '..', '..', 'index.html')
KEY = ('cat', 'series', 'type', 'sub', 'config', 'variant', 'note', 'page')
dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def leaves(p):
    kids = p.get('h') or p.get('v')
    return [x for k in kids for x in leaves(k)] if kids else [p['sym']]


def main():
    s = open(INDEX, encoding='utf-8').read()
    symbols, rows, errors = {}, {}, []
    for f in sorted(glob.glob(os.path.join(HERE, 'catalog_*.json'))):
        d = json.load(open(f, encoding='utf-8'))
        # YKKとLIXILで同じ名前の記号の形が違うことがあるので、カタログごとに分けて持つ
        pre = os.path.basename(f)[len('catalog_'):-len('.json')]
        names = {}
        for n, v in d['symbols'].items():
            same = [k for k, p in symbols.items() if p == v['prims'] and k.split('@')[0] == n]
            names[n] = same[0] if same else (n if n not in symbols else f'{n}@{pre}')
            symbols[names[n]] = v['prims']

        def rename(p):
            q = dict(p)
            for k in ('h', 'v'):
                if k in q: q[k] = [rename(x) for x in q[k]]
            if 'sym' in q:
                if q['sym'] not in names: errors.append(f'{f}: 未定義の記号 {q["sym"]}')
                q['sym'] = names.get(q['sym'], q['sym'])
            return q
        for r in d['rows']:
            figs = [{k: v for k, v in {**g, 'panes': rename(g['panes'])}.items() if v not in (None, False)} for g in r['figs']]
            rows[tuple(r[k] for k in KEY)] = figs
    figs, used = [], set()
    for name in ('DATA_APW', 'DATA_TW'):
        m = re.search(r'(const ' + name + r'\s*=\s*)(\{.*?\})(;\n)', s, re.S)
        d = json.loads(m.group(2)); live = {e[0] for l in d['codes'].values() for e in l}
        for i, t in enumerate(d['types']):
            t.pop('fig', None)
            k = tuple(t[x] for x in KEY)
            if k not in rows:
                if i in live: errors.append(f'図がない窓種: {k}')
                continue
            used.add(k)
            if rows[k] not in figs: figs.append(rows[k])
            t['fig'] = figs.index(rows[k])
        s = s[:m.start(2)] + dump(d) + s[m.end(2):]
    errors += [f'index.html にない区分: {k}' for k in rows if k not in used]
    need = {x for f in figs for g in f for x in leaves(g['panes'])}
    symbols = {k: v for k, v in symbols.items() if k in need}
    for var, val in (('FIG_SYMBOLS', symbols), ('FIGS', figs)):
        s, n = re.subn(r'(?m)^const ' + var + r' = .*;$', lambda _: f'const {var} = {dump(val)};', s)
        assert n == 1, var
    print(f'記号 {len(symbols)} 種、パネル構成 {len(figs)} 通り、窓種 {len(used)} 件')
    if errors:
        print('\n'.join(errors)); sys.exit(1)
    if '--check' in sys.argv:
        if s != open(INDEX, encoding='utf-8').read(): print('index.html が最新でない（build.py を実行してください）'); sys.exit(1)
    else:
        open(INDEX, 'w', encoding='utf-8').write(s)


if __name__ == '__main__':
    main()
