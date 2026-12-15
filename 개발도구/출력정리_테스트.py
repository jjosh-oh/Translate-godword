# -*- coding: utf-8 -*-
"""배포빌드/server.py의 OutputCleaner(번역 출력 정리)만 꺼내 시험한다. 서버·API 없이, 비용 0.

사용: python 개발도구/출력정리_테스트.py [로그.txt ...]

1) 실제로 교인 화면에 나갔던 엉뚱한 출력이 걸러지는지
2) 정상 번역이 하나도 걸리지 않는지 — 로그 파일을 주면 그 안의 모든 번역으로 확인한다
   (2026-12-14: 9,689문장에서 정상 번역 오탐 0건)
조각은 무작위 길이로 잘라 넣는다(실제 스트리밍처럼). 태그가 조각 사이에 걸쳐도 지워져야 한다.
"""
import ast, os, re, sys, random
sys.stdout.reconfigure(encoding="utf-8")
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "배포빌드", "server.py"),
           encoding="utf-8").read()
node = [n for n in ast.parse(src).body if getattr(n, "name", "") == "OutputCleaner"][0]
g = {"re": re}
exec(ast.get_source_segment(src, node), g)
OutputCleaner = g["OutputCleaner"]
random.seed(7)


def run(source, output):
    c = OutputCleaner(source)
    shown, i = "", 0
    while i < len(output):
        n = random.randint(1, 7)
        shown += c.feed(output[i:i + n])
        i += n
    rest, junk = c.finish()
    return shown + rest, junk


DROP = [  # (입력, 출력) — 버려야 하는 것 (실제 로그에서)
    ("한 주간 많은 일로 이리저리 끌려다니며 염려하고 분주했던", "translated"),
    (".", "(Awaiting the text to translate.)"),
    (".", "I'm ready to translate. Please provide the Korean text."),
    ("니다.", '[No translatable content — "니다" is an incomplete word fragment.]'),
    ("かきれ", "I'm sorry, but the text you provided appears to be Japanese (\"かきれ\"), not English."),
    ("교촌을", "[gyocheon]"),
]
FIX = [  # (입력, 출력, 화면에 나가야 할 것)
    ("종종 목회를 하면 교인들이 저를 찾아와서 마르다처럼",
     "<translation>Often, when doing ministry, church members come to me and, like Martha,</translation>",
     "Often, when doing ministry, church members come to me and, like Martha,"),
]
KEEP = [  # 정상 — 그대로 나가야 하는 것 (걸리기 쉬운 모양들)
    ("요?", "Sorry?"),
    ("마르다야.", "Martha."),
    ("번역.", "Translation."),
    ("나는 선한 목자라.", "I am the good shepherd."),
    ("죽을 지경입니다.", "I'm at the point of death."),
    ("착각할까 봐 두렵지.", "(He's) afraid people might misunderstand."),
    ("이렇게 한번 인사해 주십시오.", "Please greet one another like this."),
    ("모니터를 조금 키워 주시겠어요?", "Could you turn the monitor up a little?"),
    ("없다.", "There is none."),
]
fail = 0
for s, o in DROP:
    shown, junk = run(s, o)
    ok = junk and shown == ""
    fail += not ok
    print(("통과" if ok else "실패"), "버림  ", repr(o[:60]))
for s, o, want in FIX:
    shown, junk = run(s, o)
    ok = (not junk) and shown == want
    fail += not ok
    print(("통과" if ok else "실패"), "고침  ", repr(shown[:60]))
for s, o in KEEP:
    shown, junk = run(s, o)
    ok = (not junk) and shown == o
    fail += not ok
    print(("통과" if ok else "실패"), "그대로", repr(o[:60]))

for path in sys.argv[1:]:
    pairs, inp = [], None
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"\[[\d:]+\] (입력|번역): (.*)", line.rstrip("\n"))
        if not m:
            continue
        if m[1] == "입력":
            inp = m[2]
        elif inp is not None:
            pairs.append((inp, m[2]))
            inp = None
    dropped = [(s, o) for s, o in pairs if run(s, o)[1]]
    print("\n%s: 번역 %d개 중 버림 %d개 — 아래가 전부 엉뚱한 출력이어야 정상" % (path, len(pairs), len(dropped)))
    for s, o in dropped:
        print("   ", repr(s[:30]), "=>", repr(o[:80]))

print("\n실패 %d건" % fail)
sys.exit(1 if fail else 0)
