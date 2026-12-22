# -*- coding: utf-8 -*-
"""语文知识库 · 构建脚本：把 数据源/*.py 合成单文件 index.html
运行：python 构建.py
"""
import io, os, json, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '数据源')
sys.path.insert(0, SRC)

import 连词_A, 连词_B
from 原子 import ATOMS, RELS, NOT_CONJ, NODES, GRADE_BANDS
import 虚词, 句法, 课标, 教材课标, 文言实词, 练习题, 变式轴, 字表索引, 背诵篇目, 辨析, 名句默写, 形近字

# ---------- 连词 ----------
# 同一词形可能属多个关系（如「哪怕…也…」兼让步、假设、条件）。
# 去重时保留首条为主关系，其余关系记入 also，供详情页显示「兼类」。
rows = []
seen = {}
bad = []
# 关联副词的词形集合（这些不是连词，已移入虚词库的 ADV）
ADV_WORDS = {it[0] for cat in 虚词.ADV['cats'] for it in cat[2]}
MOVED_ADV = []
for r in 连词_A.CONN_A + 连词_B.CONN_B:
    if len(r) != 8:
        bad.append(r); continue
    if r[0] in ADV_WORDS:
        MOVED_ADV.append(r[0])
        continue
    if r[0] in seen:
        row = seen[r[0]]
        if r[2] != row['r'] and r[2] not in row['also']:
            row['also'].append(r[2])
        continue
    row = {'w': r[0], 'p': r[1], 'r': r[2], 'u': r[3],
           'e': r[4], 'n': r[5], 's': r[6], 'g': r[7], 'also': []}
    seen[r[0]] = row
    rows.append(row)

# 关系元数据补齐
for r in rows:
    if r['r'] not in RELS:
        bad.append(r); continue

# ---------- 过渡语 ----------
trans = []
seen2 = set()
for t in 连词_B.CONN_B:
    pass
from 过渡语 import TRANS
for t in TRANS:
    if len(t) != 6:
        bad.append(t); continue
    if t[0] in seen2:
        continue
    seen2.add(t[0])
    trans.append({'w': t[0], 'p': t[1], 'f': t[2], 'e': t[3], 'n': t[4], 'g': t[5]})

# ---------- 扩展表（文言 / 文学 / 写作 / 语音） ----------
_ext = json.load(io.open(os.path.join(SRC, '扩展.json'), encoding='utf-8'))

# ---------- 字表（通用规范汉字表 8105，含拼音 / 分级 / 繁体 / 异体） ----------
_zibiao = json.load(io.open(os.path.join(SRC, '通用规范汉字表.json'), encoding='utf-8'))
zibiao = _zibiao['zi']

# ---------- 量词 ----------
LIANGCI = [
 ('个体量词','个','一个人、三个苹果','通用，几乎无限制'),('个体量词','位','一位老师','敬称，只用于人'),
 ('个体量词','名','两名学生','只用于人，正式'),('个体量词','只','一只鸟、两只手','多用于动物、成对物之一'),
 ('个体量词','条','一条鱼、一条路','长条状物、河流、消息'),('个体量词','张','一张纸、一张桌子','平面物'),
 ('个体量词','把','一把伞、一把椅子','有把手或有柄的物'),('个体量词','件','一件衣服、一件事','衣服、事情'),
 ('个体量词','本','一本书','书籍、册子'),('个体量词','支','一支笔、一支队伍','杆状物、队伍、歌曲'),
 ('个体量词','枝','一枝花','花、树枝'),('个体量词','杆','一杆秤、一杆枪','有杆的器物'),
 ('个体量词','根','一根绳子、一根头发','细长物'),('个体量词','块','一块石头、一块蛋糕','块状物'),
 ('个体量词','片','一片叶子、一片云','薄而平或成片的东西'),('个体量词','朵','一朵花、一朵云','花、云'),
 ('个体量词','颗','一颗星、一颗牙齿','小而圆的东西'),('个体量词','粒','一粒米、一粒药','小而圆的颗粒'),
 ('个体量词','面','一面旗、一面镜子','有平面的东西'),('个体量词','扇','一扇门、一扇窗','门、窗'),
 ('个体量词','盏','一盏灯','灯'),('个体量词','座','一座山、一座桥','大而固定的物'),
 ('个体量词','辆','一辆车','车辆'),('个体量词','架','一架飞机、一架钢琴','有支架的器械'),
 ('个体量词','艘','一艘军舰','船只'),('个体量词','列','一列火车','成行列的'),
 ('集体量词','群','一群人、一群羊','聚集的人或动物'),('集体量词','批','一批货、一批学生','成批的'),
 ('集体量词','组','一组数据','成组的'),('集体量词','套','一套书、一套家具','成体系的组合'),
 ('集体量词','串','一串葡萄、一串钥匙','连成串的'),('集体量词','队','一队人马','排成队的'),
 ('集体量词','帮','一帮孩子','口语，多含贬义'),
 ('度量量词','米','一米布','长度'),('度量量词','公里','一公里路','长度'),('度量量词','斤','一斤肉','重量（市制）'),
 ('度量量词','公斤','一公斤米','重量（公制）'),('度量量词','克','一克盐','重量'),('度量量词','升','一升水','容量'),
 ('度量量词','平方米','一百平方米','面积'),
 ('时间量词','年','三年','时间'),('时间量词','天','五天','时间'),('时间量词','小时','两小时','时间'),
 ('时间量词','分钟','十分钟','时间'),('时间量词','秒','三秒','时间'),('时间量词','次','三次','动量（动作次数）'),
 ('时间量词','遍','两遍','动量（从头到尾）'),('时间量词','趟','一趟','走动的次数'),('时间量词','回','两回','口语次数'),
 ('时间量词','阵','一阵风','短时间'),('时间量词','场','一场雨、一场比赛','成场的事'),('时间量词','顿','一顿饭','吃饭、打骂'),
 ('时间量词','番','一番话','费心思的一次'),
 ('借用量词','杯','一杯茶','借用名词；容器计量'),('借用量词','桌','一桌菜','借用名词；容器计量'),
 ('借用量词','屋','一屋人','借用名词；容纳量'),('借用量词','脸','一脸汗','借用身体部位'),
 ('借用量词','手','一手泥','借用身体部位'),('借用量词','刀','一刀纸','借用工具'),
 ('借用量词','瓶','一瓶水','借用容器'),('借用量词','箱','一箱书','借用容器'),('借用量词','桶','一桶油','借用容器'),
 ('借用量词','碗','一碗饭','借用容器'),('借用量词','碟','一碟菜','借用容器'),('借用量词','袋','一袋米','借用容器'),
 ('借用量词','篮','一篮花','借用容器'),('借用量词','卡车','一卡车煤','借用运输工具'),
]

# ---------- 层级交叉标记：同一词形可同时是句内连词与篇章连接成分 ----------
_pian_words = {it[0] for cat in 虚词.PIAN['cats'] for it in cat[2]}
for r in rows:
    r['disc'] = r['w'] in _pian_words
    if r['disc']:
        r['u'] = r['u'] + ' · 兼篇章'

payload = {
    'meta': {'ver': 'v0.20', 'built': '2026-12-22'},
    'rels': [{'k': v['k'], 'n': v['n'], 'd': v['d'], 'g': v['g'], 'pre': v['pre'],
              'c': v['c'], 'tip': v['tip'],
              'src': '黄伯荣、廖序东《现代汉语》（增订六版）下册·复句；吕叔湘《现代汉语八百词》（增订本）'} for v in RELS.values()],
    'conn': rows,
    'trans': trans,
    'notconj': NOT_CONJ,
    'prep': {'n': 虚词.PREP['n'], 'd': 虚词.PREP['d'],
             'cats': [[c[0], c[1], [{'w': i[0], 'p': i[1], 'k': i[2], 'e': i[3], 'n': i[4], 'g': i[5]} for i in c[2]]] for c in 虚词.PREP['cats']]},
    'zhu': {'n': 虚词.ZHU['n'], 'd': 虚词.ZHU['d'],
            'cats': [[c[0], c[1], [{'w': i[0], 'p': i[1], 'k': i[2], 'e': i[3], 'n': i[4], 'g': i[5]} for i in c[2]]] for c in 虚词.ZHU['cats']]},
    'yuqi': {'n': 虚词.YUQI['n'], 'd': 虚词.YUQI['d'],
             'cats': [[c[0], c[1], [{'w': i[0], 'p': i[1], 'k': i[2], 'e': i[3], 'n': i[4], 'g': i[5]} for i in c[2]]] for c in 虚词.YUQI['cats']]},
    'pian': {'n': 虚词.PIAN['n'], 'd': 虚词.PIAN['d'],
             'cats': [[c[0], c[1], [{'w': i[0], 'p': i[1], 's': i[2], 'lv': i[3], 'u': i[4], 'e': i[5], 'n': i[6], 'g': i[7]} for i in c[2]]] for c in 虚词.PIAN['cats']]},
    'adv': {'n': 虚词.ADV['n'], 'd': 虚词.ADV['d'],
            'cats': [[c[0], c[1], [{'w': i[0], 'p': i[1], 'k': i[2], 'e': i[3], 'n': i[4], 's': i[5], 'g': i[6]} for i in c[2]]] for c in 虚词.ADV['cats']]},
    'lianjie': 虚词.LIANJIE,
    'zi': zibiao,
    'liangci': LIANGCI,
    'phrase': 句法.PHRASES,
    'comp': 句法.COMPONENTS,
    'clause': 句法.CLAUSE,
    'senttype': 句法.SENT_TYPE,
    'rhetoric': 句法.RHETORIC,
    'errors': 句法.ERRORS,
    'ext': _ext,
    'bands': 课标.BANDS,
    'recite': 课标.RECITE,
    'punct': 课标.PUNCT,
    'punct_extra': 课标.PUNCT_EXTRA,
    'duoyin': json.load(io.open(os.path.join(SRC, '多音字_209.json'), encoding='utf-8')),
    'zi_rad': [{'i': r[0], 'r': r[1], 'p': r[2], 's': r[3], 'a': r[4], 'd': r[5]} for r in 字表索引.RADICALS],
    'zi_struct': 字表索引.STRUCTS,
    'zi_struct2': 字表索引.STRUCT2,
    'zi_sm_order': 字表索引.SM_ORDER,
    'zi_ym_order': 字表索引.YM_ORDER,
    'zi_levels': 字表索引.LEVELS,
    'zi_books': 字表索引.BOOKS,
    'wy_words': 文言实词.WORDS,
    'rhetoric_q': 练习题.RHETORIC_Q,
    'errors_q': 练习题.ERROR_Q,
    'axis': 变式轴.AXIS,
    'axis_groups': 变式轴.GROUPS,
    'pairs': 辨析.PAIRS,
    'mingju': 名句默写.LINES,
    'fujinzi': {'groups': 形近字.GROUPS, 'items': 形近字.ITEMS},
    'standards': 教材课标.STANDARDS,
    'bubai': 教材课标.BUBAI,
    'module_book': 教材课标.MODULE_BOOK,
    'atoms': ATOMS,
    'atom_src': {k: v.get('src','') for k, v in ATOMS.items()},
    'rel_src': {'book':'黄伯荣、廖序东《现代汉语》（增订六版）下册·复句与虚词章','aux':'吕叔湘《现代汉语八百词》（增订本）；《现代汉语词典》（第 7 版）'},
    'nodes': ([{'id': n['id'], 'n': n['n'], 'L0': n.get('L') or n.get('L0') or '—',
               'g': n.get('g',''), 'pre': n['pre'], 'd': n['d']} for n in NODES] +
              [{'id': 'rel_' + k, 'n': v['n'] + '关系', 'L0': '句', 'g': '自测',
                'pre': ['lianci'], 'd': v['d']} for k, v in RELS.items()]),
    'gradeBands': GRADE_BANDS,
}

if bad:
    print('丢弃/异常行 %d:' % len(bad))
    for b in bad[:12]:
        print('  ', b)

stats = {
    'conn': len(rows),
    'trans': len(trans),
    'pian': sum(len(c[2]) for c in 虚词.PIAN['cats']),
    'adv': sum(len(c[2]) for c in 虚词.ADV['cats']),
    'prep': sum(len(c[2]) for c in 虚词.PREP['cats']),
    'zhu': sum(len(c[2]) for c in 虚词.ZHU['cats']),
    'yuqi': sum(len(c[2]) for c in 虚词.YUQI['cats']),
    'lianjie': len(虚词.LIANJIE),
    'zi': len(zibiao),
    'liangci': len(LIANGCI),
    'phrase': len(句法.PHRASES),
    'rhetoric': len(句法.RHETORIC),
    'errors': len(句法.ERRORS),
    'ext_tables': len(_ext),
    'ext_rows': sum(len(v['rows']) for v in _ext.values()),
    'punct': len(课标.PUNCT) + len(课标.PUNCT_EXTRA),
    'atoms': sum(len(v['items']) for v in ATOMS.values()),
    'nodes': len(NODES),
    'relations': len(RELS),
}
print('移至关联副词 %d 条: %s' % (len(MOVED_ADV), '、'.join(MOVED_ADV)))
print('统计:', stats)

tpl_path = os.path.join(HERE, '模板.html')
tpl = io.open(tpl_path, encoding='utf-8').read()
out = tpl.replace('/*__DATA__*/', 'const DATA = ' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';')
out = out.replace('__STATS__', json.dumps(stats, ensure_ascii=False))
io.open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8').write(out)
print('已生成 index.html，%d 字节' % len(out))
