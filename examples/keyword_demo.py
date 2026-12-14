"""
关键词提取工具 - Keyword Extractor for Query
=========================================================

支持的提取方法：
  1. spaCy NER (命名实体识别) + 依存句法分析

依赖安装：
  pip install spacy
  python -m spacy download en_core_web_sm
"""

import re
from collections import Counter


# ============================================================
# spaCy 单例管理（避免重复加载模型）
# ============================================================

_nlp = None


def _get_nlp():
    """懒加载单例，加载一次后续复用。"""
    global _nlp
    if _nlp is None:
        import spacy
        _nlp = spacy.load("en_core_web_sm")
    return _nlp


# ============================================================
# 核心提取：spaCy NER + 依存句法
# ============================================================

def spacy_extract(text: str) -> dict:
    """
    使用 spaCy 进行深度 NLP 分析：
      - Token 级别：词性、词性标签、依存关系、词元
      - 实体识别：NER 实体类型 + 中文解释
      - 句法结构：名词块、动词、依存配对
      - 指令语义：动作-对象配对、时间提取、频率提取

    参数:
        text: 输入文本

    返回:
        {
            "tokens":       [{text, pos, tag, dep, head, lemma, is_stop, is_space}, ...],
            "entities":     [(text, label, description), ...],
            "noun_chunks":  [{text, root, root_dep, root_pos}, ...],
            "verbs":        [lemma, ...],
            "nouns":        [text, ...],
            "dep_pairs":    [(head, dep_rel, child), ...],
            "actions":      [(verb, target), ...],
            "times":        [text, ...],
            "dates":        [text, ...],
            "numbers":      [text, ...],
            "freq_words":   [text, ...],
        }
    """
    try:
        nlp = _get_nlp()
    except ImportError:
        print("[spaCy] 未安装，请运行: pip install spacy")
        return {}
    except OSError:
        print("[spaCy] 未下载模型，请运行: python -m spacy download en_core_web_sm")
        return {}

    doc = nlp(text)

    # ---- 1. Token 级别详细信息 ----
    tokens = []
    for t in doc:
        tokens.append({
            "text":    t.text,
            "pos":     t.pos_,
            "tag":     t.tag_,
            "dep":     t.dep_,
            "head":    t.head.text,
            "lemma":   t.lemma_,
            "is_stop": t.is_stop,
            "is_space": t.is_space,
        })

    # ---- 2. 实体识别（带解释） ----
    entities = []
    for ent in doc.ents:
        desc = _explain_entity(ent.label_)
        entities.append((ent.text, ent.label_, desc))

    # ---- 3. 名词 + 动词 ----
    nouns = list(dict.fromkeys(t.text for t in doc if t.pos_ in ("NOUN", "PROPN")))
    verbs = list(dict.fromkeys(t.lemma_ for t in doc if t.pos_ == "VERB"))

    # ---- 4. 名词块（带根词信息） ----
    noun_chunks = []
    for chunk in doc.noun_chunks:
        noun_chunks.append({
            "text":     chunk.text,
            "root":     chunk.root.text,
            "root_dep": chunk.root.dep_,
            "root_pos": chunk.root.pos_,
            "start":    chunk.start_char,
            "end":      chunk.end_char,
        })

    # ---- 5. 依存配对（仅保留语义重要的关系） ----
    important_deps = {
        "ROOT", "dobj", "attr", "xcomp", "conj", "ccomp", "pobj",
        "prep", "advmod", "amod", "acl", "relcl", "agent", "iobj",
        "nummod", "nsubj", "nsubjpass", "aux", "neg", "compound",
        "mark", "det",
    }
    dep_pairs = []
    for t in doc:
        if t.dep_ in important_deps and not t.is_space:
            dep_pairs.append((t.head.text, t.dep_, t.text))

    # ---- 6. 动作-对象配对（核心：依存分析） ----
    actions = _extract_action_target_pairs(doc)

    # ---- 7. 按实体类型分类 ----
    times = [ent.text for ent in doc.ents if ent.label_ == "TIME"]
    dates = [ent.text for ent in doc.ents if ent.label_ in ("DATE", "DURATION")]
    numbers = [ent.text for ent in doc.ents if ent.label_ in ("CARDINAL", "PERCENT", "MONEY", "QUANTITY")]

    # ---- 8. 频率词提取（从 token 中识别） ----
    freq_tokens = {"every", "daily", "weekly", "monthly", "yearly",
                   "weekdays", "weekends", "recurring", "repeat",
                   "once", "twice", "regularly", "each", "per"}
    freq_words = list(dict.fromkeys(
        t.text for t in doc if t.lemma_.lower() in freq_tokens
    ))

    return {
        "tokens":       tokens,
        "entities":     entities,
        "noun_chunks":  noun_chunks,
        "verbs":        verbs,
        "nouns":        nouns,
        "dep_pairs":    dep_pairs,
        "actions":      actions,
        "times":        times,
        "dates":        dates,
        "numbers":      numbers,
        "freq_words":   freq_words,
    }


def _explain_entity(label: str) -> str:
    """返回实体类型的中文解释。"""
    explanations = {
        "TIME":      "时间（小于一天）",
        "DATE":      "日期 / 周期",
        "DURATION":  "时间段 / 持续时长",
        "CARDINAL":  "基数（数量）",
        "PERCENT":   "百分比",
        "MONEY":     "金额",
        "QUANTITY":  "度量值",
        "PERSON":    "人名",
        "ORG":       "组织机构",
        "GPE":       "地理位置 / 国家城市",
        "LOC":       "非 GPE 类地点",
        "PRODUCT":   "产品",
        "EVENT":     "事件",
        "WORK_OF_ART": "作品",
        "LAW":       "法律",
        "LANGUAGE":  "语言",
        "NORP":      "民族 / 宗教 / 政治团体",
        "FAC":       "建筑 / 设施",
        "ORDINAL":   "序数词",
    }
    return explanations.get(label, label)


def _extract_action_target_pairs(doc) -> list:
    """
    通过依存句法提取「动作 → 对象」配对。
    规则：
      - ROOT 动词的 dobj/acl/xcomp 子节点 → 直接宾语
      - conj 连接的动词，同样提取其 dobj
      - 带介词宾语 (prep → pobj) 的也纳入上下文
    """
    pairs = []
    for t in doc:
        # 找到句子根动词或并列动词
        if t.pos_ == "VERB" and t.dep_ in ("ROOT", "conj", "ccomp", "xcomp"):
            action_lemma = t.lemma_

            # 直接宾语
            for child in t.children:
                if child.dep_ == "dobj":
                    target = child.text
                    # 如果 target 有 compound 修饰（如 "do not disturb"），收集完整短语
                    compounds = [c.text for c in child.children if c.dep_ == "compound"]
                    if compounds:
                        target = " ".join(compounds) + " " + target
                    pairs.append((action_lemma, target))

                # 介词宾语（如 "at 12:30"）
                if child.dep_ == "prep":
                    pobj_children = [c.text for c in child.children if c.dep_ == "pobj"]
                    if pobj_children:
                        pairs.append((action_lemma, f"{child.text} {' '.join(pobj_children)}"))

            # 如果没有找到 dobj，检查 acl 关系
            if not any(p[0] == action_lemma for p in pairs):
                for child in t.children:
                    if child.dep_ in ("acl", "xcomp") and child.pos_ == "VERB":
                        for grandchild in child.children:
                            if grandchild.dep_ == "dobj":
                                pairs.append((child.lemma_, grandchild.text))

    # 去重保序
    seen = set()
    unique_pairs = []
    for p in pairs:
        key = (p[0].lower(), p[1].lower())
        if key not in seen:
            seen.add(key)
            unique_pairs.append(p)

    return unique_pairs


# ============================================================
# 格式化输出
# ============================================================

def print_separator(title: str = "", width: int = 70):
    print(f"\n{'=' * width}")
    if title:
        print(f"  {title}")
        print(f"{'=' * width}")


def print_spacy_result(text: str, result: dict, verbose: bool = True):
    """打印完整的 spaCy 分析结果。"""

    print(f"\n📝 输入句子:")
    print(f'   "{text}"')

    # ---- 1. 实体识别 ----
    print_separator("1. 命名实体识别 (NER)")
    if result.get("entities"):
        print(f"  {'实体文本':<30s} {'类型':<10s} {'说明'}")
        print(f"  {'-' * 65}")
        for ent_text, label, desc in result["entities"]:
            print(f"  {ent_text:<30s} [{label:<8s}] {desc}")
    else:
        print("  （未识别到实体）")

    # ---- 2. 动作-对象配对 ----
    print_separator("2. 动作-对象配对 (Action-Target)")
    if result.get("actions"):
        for verb, target in result["actions"]:
            print(f"  {verb:<15s} ──→  {target}")
    else:
        print("  （未提取到动作-对象配对）")

    # ---- 3. 指令语义汇总 ----
    print_separator("3. 指令语义汇总")
    times = result.get("times", [])
    dates = result.get("dates", [])
    numbers = result.get("numbers", [])
    freq_words = result.get("freq_words", [])
    verbs = result.get("verbs", [])
    noun_chunks = result.get("noun_chunks", [])

    if verbs:
        print(f"  动词 (Verbs):         {verbs}")
    if noun_chunks:
        nc_texts = [nc["text"] for nc in noun_chunks]
        print(f"  名词块 (Noun Chunks): {nc_texts}")
    if times:
        print(f"  时间 (Time):          {times}")
    if dates:
        print(f"  日期/周期 (Date):     {dates}")
    if numbers:
        print(f"  数量 (Number):        {numbers}")
    if freq_words:
        print(f"  频率词 (Frequency):   {freq_words}")

    if not verbose:
        return

    # ---- 4. 实体标注可视化 ----
    print_separator("4. 实体标注可视化")
    annotated = _annotate_text(text, result.get("entities", []))
    for line in annotated:
        print(f"  {line}")

    # ---- 5. Token 级别分析 ----
    print_separator("5. Token 级别分析")
    tokens = result.get("tokens", [])
    if tokens:
        # 过滤掉空白 token
        non_space = [t for t in tokens if not t["is_space"]]
        print(f"  {'Token':<16s} {'POS':<8s} {'Tag':<8s} {'Dep':<12s} {'Head':<14s} {'Lemma':<14s} {'Stop'}")
        print(f"  {'-' * 90}")
        for t in non_space:
            stop_mark = "■" if t["is_stop"] else ""
            print(f"  {t['text']:<16s} {t['pos']:<8s} {t['tag']:<8s} "
                  f"{t['dep']:<12s} {t['head']:<14s} {t['lemma']:<14s} {stop_mark}")
        print()
        print(f"  POS 说明: NOUN=名词  VERB=动词  PROPN=专有名词  ADP=介词  DET=限定词")
        print(f"            CCONJ=并列连词  NUM=数词  ADV=副词  ADJ=形容词  AUX=助动词")
        print(f"  Stop ■ = 停用词（the, an, at, to 等功能词）")

    # ---- 6. 依存句法 ----
    print_separator("6. 依存句法关系 (Dependency)")
    dep_pairs = result.get("dep_pairs", [])
    if dep_pairs:
        # 构建缩进树
        print(f"  {'Head':<15s} ──[{'Rel':^10s}]──▶ {'Child'}")
        print(f"  {'-' * 55}")
        for head, rel, child in dep_pairs:
            print(f"  {head:<15s} ──[{rel:^10s}]──▶ {child}")
        print()
        print(f"  Dep 说明: ROOT=根  dobj=直接宾语  prep=介词  pobj=介词宾语")
        print(f"            conj=并列  det=限定词  nummod=数字修饰  advmod=副词修饰")
        print(f"            compound=复合词  amod=形容词修饰  acl=定语从句")
    else:
        print("  （无依存数据）")

    # ---- 7. 名词块详情 ----
    print_separator("7. 名词块详情 (Noun Chunks)")
    if noun_chunks:
        for nc in noun_chunks:
            print(f"  \"{nc['text']}\"  ←  root=\"{nc['root']}\" ({nc['root_pos']}/{nc['root_dep']})")
    else:
        print("  （无名词块）")


def _annotate_text(text: str, entities: list) -> list:
    """在原文中标注实体，返回可视化行。"""
    if not entities:
        return [f"  {text}"]

    lines = []
    offset = 0
    for ent_text, label, desc in entities:
        # 找到实体在原文中的位置
        idx = text.find(ent_text, offset)
        if idx == -1:
            idx = text.find(ent_text)  # 回退：全文本搜索

        # 实体前的普通文本
        if idx > offset:
            plain = text[offset:idx]
            lines.append(f"  {plain}")

        # 标注实体
        lines.append(f"  ┌{'─' * (len(ent_text) + 4)}┐")
        lines.append(f"  │ {ent_text:^{len(ent_text) + 2}s} │ [{label}] {desc}")
        lines.append(f"  └{'─' * (len(ent_text) + 4)}┘")

        offset = idx + len(ent_text)

    # 实体后的普通文本
    if offset < len(text):
        lines.append(f"  {text[offset:]}")

    return lines


# ============================================================
# 批量处理 + 汇总对比
# ============================================================

def batch_extract(sentences: list) -> list:
    """批量提取，返回结果列表。"""
    return [spacy_extract(s) for s in sentences]


def print_comparison(sentences: list, results: list):
    """多句对比表格。"""
    print_separator("多句对比汇总", width=80)
    print(f"  {'#':<3s} {'句子':<45s} {'动词':<20s} {'实体':<15s}")
    print(f"  {'-' * 83}")

    for i, (sent, res) in enumerate(zip(sentences, results), 1):
        # 截断长句子
        sent_short = sent[:42] + "..." if len(sent) > 45 else sent
        verbs_str = ", ".join(res.get("verbs", []))
        ents_str = ", ".join(f"{e[1]}" for e in res.get("entities", []))
        print(f"  {i:<3d} {sent_short:<45s} {verbs_str:<20s} {ents_str:<15s}")

    # 动作-对象汇总
    print()
    print(f"  动作-对象配对汇总:")
    for i, (sent, res) in enumerate(zip(sentences, results), 1):
        actions = res.get("actions", [])
        if actions:
            pairs_str = "; ".join(f"{v}→{t}" for v, t in actions)
            print(f"  {i}. {pairs_str}")
        else:
            print(f"  {i}. （无配对）")


# ============================================================
# 主函数
# ============================================================

def main():
    # ---- 测试用例 ----
    test_sentences = [
        "set an alarm at 12:30 pm every Friday and Sunday, disable the vibration",
        "enable do not disturb mode from 10:00 pm to 7:00 am on weekdays",
        "create a reminder to call mom every Saturday morning at 9 am",
        "turn off bluetooth and wifi, set brightness to 30 percent",
        "schedule a meeting next Tuesday at 3:00 pm, repeat weekly",
        "mute notifications during work hours and enable silent mode at night",
    ]

    print("=" * 70)
    print("  关键词提取工具 - Keyword Extractor (spaCy NER)")
    print("=" * 70)

    # ---- 逐句详细分析 ----
    for i, sentence in enumerate(test_sentences, 1):
        print(f"\n{'#' * 70}")
        print(f"  第 {i} 句（共 {len(test_sentences)} 句）")
        print(f"{'#' * 70}")

        result = spacy_extract(sentence)
        if result:
            print_spacy_result(sentence, result, verbose=True)

    # ---- 批量对比 ----
    results = batch_extract(test_sentences)
    print_comparison(test_sentences, results)


if __name__ == "__main__":
    main()