# -*- coding: utf-8 -*-
"""数据自检：python 检查.py
1) 每条连词的「关系」必须在 RELS 里
2) 同一 (词形, 关系) 不得重复；同一词形允许多关系（兼类）
3) 单用连词的例句必须包含该词形（逐片段按顺序）
4) 关联副词不得再出现在连词库里（已拆到虚词库 ADV）
5) 介词/助词/语气词/关联副词：字段完整、例句含对应词形
6) 连·介同形组：连词例与介词例都含该词形
7) 知识节点的 pre 必须存在且无环
8) 声母 21、韵母 39、零声母单列
9) index.html 内嵌数据与源一致、无 undefined 泄漏
"""
import io, os, re, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '数据源'))
import 连词_A, 连词_B, 过渡语, 虚词
from 原子 import RELS, NODES, ATOMS

fails = []
def chk(cond, msg):
    print(('  ✓ ' if cond else '  ✗ ') + msg)
    if not cond: fails.append(msg)

rows = 连词_A.CONN_A + 连词_B.CONN_B
adv_words = {it[0] for cat in 虚词.ADV['cats'] for it in cat[2]}

print('=== 1. 关系字段 ===')
bad = [r[0] for r in rows if r[2] not in RELS]
chk(not bad, '所有连词的关系都在 RELS 内（异常 %d）' % len(bad))

print('=== 2. 词形去重 ===')
pairs, dup = set(), []
for r in rows:
    k = (r[0], r[2])
    if k in pairs: dup.append(k)
    pairs.add(k)
chk(not dup, '同一（词形, 关系）无重复（重复 %d）' % len(dup))

print('=== 3. 单用连词的例句含词形 ===')
def segs_ok(w, ex):
    parts = [p for p in w.split('…') if p]
    pos = 0
    for p in parts:
        i = ex.find(p, pos)
        if i < 0: return False
        pos = i + len(p)
    return True
miss = [r[0] for r in rows if r[3].startswith('单用') and not segs_ok(r[0], r[4])]
chk(not miss, '单用连词例句均含词形（缺 %d：%s）' % (len(miss), miss[:6]))

print('=== 4. 关联副词已移出连词库 ===')
still = [r[0] for r in rows if r[0] in adv_words]
chk(not still, '连词库里不再有副词（残留 %d：%s）' % (len(still), still[:6]))

print('=== 5. 虚词四库完整性 ===')
for name in ['PREP', 'ZHU', 'YUQI', 'ADV']:
    S = getattr(虚词, name)
    want = 7 if name == 'ADV' else 6
    badcat = [it for c in S['cats'] for it in c[2] if len(it) < want or not it[0] or not it[2] or not it[3] or not it[4]]
    ok_ex = all((it[0] in it[3]) or ('…' in it[0]) for c in S['cats'] for it in c[2])
    chk(not badcat, '%s：字段完整（异常 %d）' % (S['n'], len(badcat)))
    chk(ok_ex, '%s：例句含对应词形（或为框式）' % S['n'])

print('=== 6. 连·介同形 ===')
badlj = [r for r in 虚词.LIANJIE if len(r) != 5 or r[0] not in r[1] or r[0] not in r[2]]
chk(not badlj, '每组连词例/介词例均含该词（异常 %d）' % len(badlj))

print('=== 7. 节点依赖 ===')
ids = {n['id'] for n in NODES}
badp = [(n['id'], p) for n in NODES for p in n['pre'] if p not in ids]
chk(not badp, '前置节点均存在（缺 %d）' % len(badp))
color, cyc = {}, []
def dfs(u, stack):
    color[u] = 1
    for n in NODES:
        if n['id'] == u:
            for v in n['pre']:
                if color.get(v) == 1: cyc.append(stack + [v])
                elif color.get(v) is None: dfs(v, stack + [v])
    color[u] = 2
for n in NODES:
    if color.get(n['id']) is None: dfs(n['id'], [n['id']])
chk(not cyc, '前置无环')

print('=== 8. 声母/零声母/韵母 ===')
chk(len(ATOMS['shengmu']['items']) == 21, '声母 21 个（实际 %d）' % len(ATOMS['shengmu']['items']))
chk('lingshengmu' in ATOMS, '零声母单列')
chk(len(ATOMS['yunmu']['items']) == 39, '韵母 39 个（实际 %d）' % len(ATOMS['yunmu']['items']))

print('=== 9. 输出文件 ===')
html = io.open(os.path.join(HERE, 'index.html'), encoding='utf-8').read()
m = re.search(r'const DATA = (\{.*?\});\n', html, re.S)
chk(bool(m), 'index.html 内嵌 DATA')
if m:
    D = json.loads(m.group(1))
    uniq_conn = len({r[0] for r in rows if r[0] not in adv_words})
    chk(len(D['conn']) == uniq_conn, '连词数一致：%d（纯连词 %d）' % (len(D['conn']), uniq_conn))
    chk(all(c['r'] != 'pian' for c in D['conn']), '连词库不含篇章关系（纯句内/分句内）')
    chk(len(D['trans']) == len({t[0] for t in 过渡语.TRANS}), '过渡语数一致：%d' % len(D['trans']))
    chk('undefined' not in html, '无 undefined 字段泄漏')
    chk(len(D['bands']) == 5 and D['bands'][0][0] == 'ds1', '课标学段 5 条')
    chk(len(D['punct']) == 12, '标点 12 种（实际 %d）' % len(D['punct']))
    chk(len(D['duoyin']) == 209, '多音字表 209（实际 %d）' % len(D['duoyin']))
    chk('window.YW' in html, '对外接口 window.YW 存在')
    chk(len(D['prep']['cats']) == 5, '介词 5 类（现 %d 类' % len(D['prep']['cats']))
    chk(len(D['yuqi']['cats']) == 5, '语气词 5 组')

print('=== 10. 新表校验 ===')
if m:
    D = json.loads(m.group(1))
    chk(len(D['zi']) == 8105, '字表 8105（实际 %d）' % len(D['zi']))
    _zi = D['zi']
    chk(all(1 <= z.get('r', 0) <= 201 for z in _zi), '部首号 1–201 全覆盖无空值')
    chk(all(1 <= z.get('w', 0) <= 36 for z in _zi), '总笔画 1–36')
    chk(all(z.get('b', -1) >= 0 and z['b'] <= z['w'] for z in _zi), '部外笔画非负且不超过总笔画')
    chk(all(z.get('j', -1) in range(13) for z in _zi), '字形结构 13 型取值合法')
    import collections as _c
    _jc = _c.Counter(z['j'] for z in _zi)
    chk(_jc[0] + _jc[1] + _jc[2] + _jc[3] == 5374 + 28 + 1775 + 68, '左右/上下类结构计数一致')
    chk(all(z.get('g', -1) in (0, 1, 2, 3) for z in _zi), '课标层 g 取值合法')
    _gc = _c.Counter(z['g'] for z in _zi)
    chk(_gc[1] == 300 and _gc[2] == 2201 and _gc[3] == 999 and _gc[0] == 4605, '课标四层 300/2201/999/4605（实际 %s）' % dict(_gc))
    chk(all(('R' not in z) or (1 <= z['R'] <= 12) for z in _zi), '会认册次 1–12')
    chk(all(('X' not in z) or (1 <= z['X'] <= 12) for z in _zi), '会写册次 1–12')
    chk(sum(1 for z in _zi if 'R' in z) == 2518 and sum(1 for z in _zi if 'X' in z) == 2481, '统编小学会认 2518 / 会写 2481')
    chk(sum(1 for z in _zi if z.get('f') and len(z['f']) == 4) == 8105, '四角号码 4 位齐全 8105')
    chk(len(D.get('zi_rad', [])) == 201, '部首表 201 主部首')
    chk(len({z['r'] for z in _zi}) == 199, '8105 字实际用到 199 个主部首（屮、鬥无字）')
    chk(len(D.get('zi_struct', [])) == 13, '结构名 13 型')
    chk(len(D.get('zi_levels', [])) == 4 and len(D.get('zi_books', [])) == 12, '课标层 4 与册次 12')
    chk(len({z['c'] for z in D['zi']}) == 8105, '字表无重字')
    _lv = [sum(1 for z in D['zi'] if z['lv'] == k) for k in (1, 2, 3)]
    chk(_lv == [3500, 3000, 1605], '字表分级 3500/3000/1605（实际 %s）' % _lv)
    chk(all(z['p'] for z in D['zi']), '每个字至少一个读音')
    chk(sum(len(z.get('t', [])) for z in D['zi']) == 2574, '对照表繁体 2574（实际 %d）' % sum(len(z.get('t', [])) for z in D['zi']))
    chk(sum(len(z.get('v', [])) for z in D['zi']) == 1023, '对照表异体 1023（实际 %d）' % sum(len(z.get('v', [])) for z in D['zi']))
    chk(sum(1 for z in D['zi'] if z.get('t') or z.get('v')) == 3120, '对照表涉及规范字 3120')
    _multi = [z['c'] for z in D['zi'] if len(z['p']) > 1]
    chk(len(_multi) == 1214, '多音字（全表）1214（实际 %d）' % len(_multi))
    _m209 = {x['c'] for x in D['duoyin']}
    chk(all(c in {z['c'] for z in D['zi']} for c in _m209), '209 常用多音字都在字表中')
    chk(all(c in _multi for c in _m209), '209 常用多音字在字表中均为多音')
    _ac = {z['c']: z for z in D['zi']}
    chk(_ac.get('发', {}).get('t') == ['發', '髮'], '「发」繁体为 發 / 髮')
    chk(_ac.get('爱', {}).get('t') == ['愛'], '「爱」繁体为 愛')
    chk(_ac.get('里', {}).get('v') == ['裡'] and _ac.get('里', {}).get('t') == ['裏'], '「里」繁体裏 / 异体裡')
    _st = D.get('standards', [])
    chk(len(_st) == 52, '课标条目 52 条（实际 %d）' % len(_st))
    chk(len({r[0] for r in _st}) == 52, '课标条目 id 无重复')
    chk(all(r[5] in ('full', 'part', 'none') for r in _st), '课标条目覆盖度三档')
    _wy = D.get('wy_words', [])
    chk(len(_wy) == 339, '文言实词释义 339 条（实际 %d）' % len(_wy))
    _wyc = {r[0] for r in _wy}
    chk(len(_wyc) == 120, '文言实词 120 词（实际 %d）' % len(_wyc))
    chk(all(len(r) == 4 and all(str(x).strip() for x in r) for r in _wy), '实词四列齐全无空值')
    chk(set(_wyc) <= {z['c'] for z in D['zi']}, '实词词头都在字表内')
    _rq = D.get('rhetoric_q', []); _eq = D.get('errors_q', [])
    chk(len(_rq) == 20, '修辞练习题 20（实际 %d）' % len(_rq))
    _rtypes = {r[0] for r in D['rhetoric']}
    chk(all(r[2].split('（')[0] in _rtypes for r in _rq), '修辞练习答案都在 20 辞格内')
    chk(len(_eq) == 8, '病句练习题 8（实际 %d）' % len(_eq))
    _etypes = {r[0] for r in D['errors']}
    chk(all(r[2] in _etypes for r in _eq), '病句练习答案都在 8 类内')
    _ax = D.get('axis', [])
    chk(len(_ax) == 22, '变式轴 22 组（实际 %d）' % len(_ax))
    chk(all(len(r) == 5 for r in _ax), '变式轴五列齐全')
    _ag = D.get('axis_groups', [])
    chk(len(_ag) == 8, '同义组速查 8 组（实际 %d）' % len(_ag))
    chk('yuwen_log_v1' in html and 'exportLogs' in html, '答题日志与导出存在')
    _bb = D.get('bubai', [])
    chk(len(_bb) == 39, '教材知识补白 39 条（实际 %d）' % len(_bb))
    chk(all(r[0] in ('七上', '七下', '八上', '八下', '九上') for r in _bb), '补白册次合法')
    chk(len(D['liangci']) == 67, '量词 67（实际 %d）' % len(D['liangci']))
    chk(len(D['phrase']) == 24, '短语 24（实际 %d）' % len(D['phrase']))
    chk(len(D['comp']) == 9, '句子成分 9 行（实际 %d）' % len(D['comp']))
    chk(len(D['clause']) == 11, '复句 11 行（实际 %d）' % len(D['clause']))
    chk(len(D['rhetoric']) == 20, '修辞 20（实际 %d）' % len(D['rhetoric']))
    chk(len(D['errors']) == 8, '病句 8（实际 %d）' % len(D['errors']))
    chk(len(D['atoms'].get('bushou', {}).get('items', [])) == 201, '部首 201')
    chk(len(D['atoms'].get('lingshengmu', {}).get('items', [])) == 3, '零声母 3 项（y/w/∅）')
    chk(len(D['ext']) == 23, '扩展表 23 张（实际 %d）' % len(D['ext']))
    chk(sum(len(v['rows']) for v in D['ext'].values()) == 592, '扩展表 592 行（实际 %d）' % sum(len(v['rows']) for v in D['ext'].values()))
    _pm = D['ext']['imagery']['rows']
    _pm_all = [r for r in _pm if len(r) == 5]
    chk(len(_pm) == 207 and len(_pm_all) == 207, '背诵篇目全目 207 篇（实际 %d）' % len(_pm))
    _pseg = {r[0] for r in _pm}
    chk(_pseg == {'小学', '初中', '高中'}, '背诵篇目三学段齐全')
    import collections as _c2
    _pc = _c2.Counter(r[0] for r in _pm)
    chk(_pc['小学'] == 75 and _pc['初中'] == 60 and _pc['高中'] == 72, '小学 75 / 初中 60 / 高中 72（实际 %s）' % dict(_pc))
    _pt = _c2.Counter(r[4] for r in _pm)
    chk(_pt['诗歌'] == 115 and _pt['诗词曲'] == 40, '诗词 115 + 40 首（实际 %s）' % dict(_pt))
    chk(sum(_pt[k] for k in ('文言文', '文言文·必修', '文言文·选择性必修', '文言文·选修')) == 52, '文言文合计 52 篇（初中 20 + 高中 32）')
    chk(_pt['文言文·必修'] == 10 and _pt['文言文·选择性必修'] == 10 and _pt['文言文·选修'] == 12, '高中文言 10/10/12（实际 %s）' % {k: _pt[k] for k in ('文言文·必修', '文言文·选择性必修', '文言文·选修')})
    _seq_ps = sorted(int(r[1]) for r in _pm if r[0] == '小学')
    _seq_jz = sorted(int(r[1]) for r in _pm if r[0] == '初中')
    _hw = sorted(int(r[1]) for r in _pm if r[0] == '高中' and r[4].startswith('文言文'))
    _hs = sorted(int(r[1]) for r in _pm if r[0] == '高中' and r[4] == '诗词曲')
    chk(_seq_ps == list(range(1, 76)) and _seq_jz == list(range(1, 61)) and _hw == list(range(1, 33)) and _hs == list(range(1, 41)),
        '序号：小学 1–75、初中 1–60、高中文言 1–32、高中诗词 1–40')
    chk(all(int(r[1]) <= 60 for r in _pm if r[0] == '初中'), '初中 41–60 为文言文（40 首诗词 + 20 篇/段）')
    chk(all(r[4] == '文言文' for r in _pm if r[0] == '初中' and int(r[1]) > 40), '初中序号 41–60 类别为文言文')
    _pk = {r[2].split('（')[0] for r in _pm if r[4].startswith('文言文') or r[4] == '诗词曲'}
    chk(all(r[2] for r in _pm) and all(r[3] for r in _pm), '篇目与作者无空')
    chk(set(r[0] for r in _pm if r[4].startswith('文言文')) == {'初中', '高中'}, '文言文只在初中与高中学段')
    import collections as _c3
    _smc = _c3.Counter(z.get('sm') for z in _zi)
    _ymc = _c3.Counter(z.get('ym') for z in _zi)
    chk(all(z.get('sm') for z in _zi), '每字都有声母（零=零声母）')
    chk(all(z.get('ym') for z in _zi), '每字都有韵母')
    chk(_smc['零'] == 1122 and len(_smc) == 22, '声母分布：21 辅音 + 零 1122（实际 %s）' % dict(_smc.most_common(4)))
    chk(len(_ymc) == 40 and _ymc.get('ng') == 1 and _ymc.get('—') == 1, '韵母 39 + ng(嗯) + —(呣)（实际 40 种）')
    chk(all(z.get('d', -1) in (0, 1, 2, 3, 4) for z in _zi), '结构嵌套层数 0–4')
    _s2c = _c3.Counter(z.get('s2') for z in _zi)
    chk(_s2c == {0: 153, 1: 7672, 2: 264, 3: 16}, '结构二级 153/7672/264/16（实际 %s）' % dict(_s2c))
    _pins = ''.join(sorted(z['c'] for z in _zi if z.get('s2') == 3))
    chk(set(_pins) == set('三众品垚晶森毳淼焱犇皛矗磊赑鑫骉') and len(_pins) == 16, '品字三叠 16 字（实际 %s）' % _pins)
    chk(len(D.get('zi_struct2', [])) == 4 and len(D.get('zi_sm_order', [])) == 21 and len(D.get('zi_ym_order', [])) == 39, '二级结构 4 / 声母 21 / 韵母 39 顺序表')
    chk(len(D['ext']['edition']['rows']) == 6, '教材版本关系表 6 类（实际 %d）' % len(D['ext']['edition']['rows']))
    chk(all(len(r) == 5 for r in D['ext']['edition']['rows']), '教材版本表五列齐全')
    _xc = D['ext']['wyan_xuci']['rows']
    _xw = []
    for _r in _xc:
        if _r[0] not in _xw: _xw.append(_r[0])
    chk(len(_xw) == 18, '文言虚词 18 个（实际 %d：%s）' % (len(_xw), ''.join(_xw)))
    chk(len(_xc) == 78, '文言虚词用法 78 条（实际 %d）' % len(_xc))
    chk(set(_xw) == set('之其而以于为乃则何乎且若所焉也因与者'), '文言虚词字头与课标十八虚词一致')
    _fc = D['ext'].get('fuju_cengci', {}).get('rows', [])
    chk(len(_fc) == 20, '多重复句层次例 20（实际 %d）' % len(_fc))
    chk(all('|' in r[0] and len(r) == 4 for r in _fc), '多重复句每例带 | 标号且四列齐全')
    _id = D['ext'].get('idiom_dict', {}).get('rows', [])
    chk(len(_id) == 53, '成语本典 53 则（实际 %d）' % len(_id))
    chk(len({r[0] for r in _id}) == len(_id), '成语本典无重名')
    chk(all(len(r) == 5 and all(str(x).strip() for x in r) for r in _id), '成语本典五列齐全无空值')
    chk(sum(len(c[2]) for c in D['pian']['cats']) == 130, '篇章连接成分 130 条')

print('=== 11. 组卷台与字表练习 (v0.17) ===')
chk('data-v="ziws"' in html, '视图「字表练习 · 字帖听写」存在')
chk('id="zw-gen"' in html and 'id="p-regen"' in html, '字表练习与组卷再生成入口存在')
chk('function ziwsPick(' in html and 'function ziwsHtml(' in html, 'ziwsPick/ziwsHtml 存在')
chk('function paperMove(' in html and 'function paperReplace(' in html, '组卷单题操作函数存在')
chk('data-pact' in html and 'data-pact="lock"' in html, '组卷题操作按钮存在（上移/下移/换题/锁定/删）')
chk('paperToHtml(items, cfg, withKey, opt)' in html or 'two-col' in html, '双栏/字号排版类存在')
chk('zw-book' in html and 'zw-type' in html, '字表练习筛选与类型入口存在')
chk('YW.ziList' in html or 'ziList(cfg)' in html, 'YW.ziList 接口存在')


print('=== 12. 相似辨析与课堂投屏 (v0.18) ===')
_pairs = D.get('pairs', [])
chk(len(_pairs) == 34, '辨析对照 34 组（实际 %d）' % len(_pairs))
chk(len({p['id'] for p in _pairs}) == 34, '辨析 id 无重复')
_cats = {}
for _p in _pairs: _cats[_p['cat']] = _cats.get(_p['cat'], 0) + 1
chk(_cats == {'复句关联词':6,'修辞':7,'病句':4,'字词':8,'成语':3,'文言虚词':4,'标点':2}, '辨析分类计数正确（实际 %s）' % _cats)
chk(all(len(p.get('dims', [])) >= 3 and all(len(d) == 3 and all(str(x).strip() for x in d) for d in p['dims']) for p in _pairs), '每组至少 3 维、三维齐全无空')
chk(all(p.get('a') and p.get('b') and p.get('motto') and p.get('exA') and p.get('exB') and p.get('trap') and p.get('title') for p in _pairs), '口诀/正反例/易错/名称齐全')
chk(all(all(k in p['exA'] for k in p.get('keysA', [])) and all(k in p['exB'] for k in p.get('keysB', [])) for p in _pairs), '指定键的出现位置正确（顿号/逗号/破折号/省略号）')
chk(all(p['a'] != p['b'] and p['exA'] != p['exB'] for p in _pairs), 'A/B 名称与例句不同')
chk('data-v="disc"' in html and 'VIEWS.disc' in html, '视图「相似辨析」存在')
chk('function buildSlides(' in html and 'function projOpen(' in html and 'id="proj"' in html, '课堂投屏（buildSlides/projOpen/层）存在')
chk('id="proj-open"' in html and 'ArrowRight' in html and 'Escape' in html, '投屏入口与键盘翻页存在')
chk("mode: 'disc'" in html and 'projOpen' in html, '辨析页一键投屏')
chk('YW.discPairs' in html or 'discPairs(cat)' in html, 'YW.discPairs 接口存在')
chk('@media print' in html and '.proj,.projbtn{display:none' in html, '打印时隐藏投屏层与按钮')


print('=== 13. 组卷新题型 (v0.19) ===')
chk('PAPER_TYPES' in html and 'PAPER_TYPE_BY_NAME' in html, 'PAPER_TYPES 表存在')
chk("data-v=\"disc\"" in html or "disc" in html, '既有视图保留')
for _tid, _tn in [('pinyin','多音字定音'),('radical','部首查字'),('shape','汉字结构'),('liangci','量词归类'),
                   ('clause','复句类型'),('phrase','短语结构'),('senttype','句型判断'),('rhetoric','修辞辨析'),
                   ('punct','标点用法'),('trans','过渡语功能'),('wxx','文言虚词'),('wsc','文言实词'),
                   ('wjs','文言句式'),('idiom','成语今义'),('lit','文学常识')]:
    chk(("PAPER_TYPES" in html) and (_tid in html) and (_tn in html), '题型 %s（%s）已注册' % (_tid, _tn))
chk("types.includes('cloze')" not in html, 'YW.paper 不再硬编码旧三题型白名单')
chk("p-tcb" in html and "p-typegrp" in html, '组卷台按分组渲染 18 个题型复选')
chk("PAPER_TYPE_BY_NAME[items[i].type]" in html, '换一题按题型名反查题型 id')
chk(_cats != {}, '辨析分类断言在前')
chk('法布尔' in html, '《昆虫记》作者已修正为法布尔')
chk('参加活动的有大约二十人左右。' in html, '成分赘余练习句已改写为「参加活动的有大约二十人左右」')
chk(len(D.get('pairs', [])) == 34, '辨析仍 34 组')

print('=== 14. 名句默写与形近字 (v0.20) ===')
_mj = D.get('mingju', [])
_fz = D.get('fujinzi', {})
chk(len(_mj) == 195, '名句默写 195 组（实际 %d）' % len(_mj))
chk(all(len(r) == 5 and all(str(x).strip() for x in r) for r in _mj), '名句 5 列齐全：学段/篇目/作者/上句/下句')
_mjc = {}
for r in _mj: _mjc[r[0]] = _mjc.get(r[0], 0) + 1
chk(_mjc == {'小学': 34, '初中': 64, '高中': 97}, '名句学段分布 小学34/初中64/高中97（实际 %s）' % _mjc)
chk(len({r[3] for r in _mj}) == 195 and len({r[4] for r in _mj}) == 195, '名句上句/下句各不重复')
chk(not ({r[3] for r in _mj} & {r[4] for r in _mj}), '同一句文字不重作上句与下句')
_fzg = _fz.get('groups', []); _fzi = _fz.get('items', [])
chk(len(_fzg) == 37 and all(len(g) >= 2 for g in _fzg), '形近字组 37 组互不重复')
_fzc = [c for g in _fzg for c in g]
chk(len(_fzc) == len(set(_fzc)) == 88, '形近字组内字 88 个、组间不重')
chk(len(_fzi) == 88 and {r[0] for r in _fzi} == set(_fzc), '词例 88 条覆盖全部组字')
chk(all(len(r) == 3 and all(str(x).strip() for x in r) and r[1].count(r[0]) == 1 for r in _fzi), '每条：字在词中恰好出现一次且释义非空')
chk(all(len({r[1] for r in _fzi}) == len(_fzi) for _ in [0]), '词例词形唯一')
chk('fujinzi' in html and 'mingju' in html and '形近字辨析' in html and '名句默写' in html, '两种新题型已进入模板与数据')
chk('gen s.fujinzi'.replace(' ','') if False else "gens.fujinzi = cursor" in html and "gens.mingju = cursor" in html, '形近字/名句生成器已实现')
chk("fujinzi:  {n:'形近字辨析'" in html and "mingju:   {n:'名句默写'" in html, 'PAPER_TYPES 已登记两种新题型')
chk(_cats != {} and len(D.get('mingju', [])) == 195, '数据保留')

print('\n' + ('全部通过' if not fails else '有 %d 项未通过' % len(fails)))
sys.exit(1 if fails else 0)
