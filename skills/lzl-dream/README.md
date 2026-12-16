<p align="center">
  <strong>简体中文</strong> · <a href="./README.en.md">English</a>
</p>

<div align="center">

# lzl-dream · 纯传统中国占梦

<img src="./assets/hero.jpg" alt="lzl-dream 梦林青绿山水卷首画" width="880" />

**不套现代心理学术语，专守中国历代占梦典籍与四时节令推演，让每一个梦境都查得到出处、读得懂人话。**

</div>

---

## 它和普通解梦有什么不一样？

很多“解梦”要么只丢给你一句含糊吉凶，要么硬往焦虑、潜意识上套。`lzl-dream` 走的是纯粹的**中国传统占梦路子**：

- **先辨梦从哪里来，再谈吉凶**：按照《周礼》与《黄帝内经》的古法，先分辨这是身体劳累引发的“病梦”、日有所思的“思梦”，还是真正有象可占的梦，不拿一句套话吓唬人。
- **翻遍五部古籍互相印证**：把《梦林玄解》《断梦秘书》、古本《周公解梦》《古今图书集成·梦部》与先秦两汉医道典籍共 **3,505 条原辞**整理入库。每次解梦都会实实在在查出原文对比着讲，绝不凭记忆胡编假古文。
- **现代事物也能对上古人思路**：梦到坐飞机、电梯失重、手机摔碎或高楼倒塌，也能通过传统“取象”思路与古籍谐音、器物意象搭上桥，并明确告诉你哪部分是原文、哪部分是古今推演。
- **先轻问三四个细节，记不清也能直接解**：梦是往亮处走还是往暗处去、醒来时身体累不累、大概在什么时辰做的——答得出就断得更细，答不出也不卡壳，直接按已知信息给出实在参考。

---

## 对话起来是什么感觉？

> **你：** 昨晚凌晨四点左右梦见一条黑蛇咬了我一口，后来被我打死了，帮我解一下。
>
> **助手：**
> 1. 先按**做梦日期与平旦时令**核对当日节气与气令旺衰；
> 2. 从古籍库中翻出《梦林玄解》《断梦秘书》《周公解梦》关于“黑蛇”“蛇咬”“打死”的原辞并列对照；
> 3. 先筛查是不是近期受寒或身体劳乏引起的象，再结合“先受惊后制服”的梦境转折，用白话告诉你眼下做事该留意什么、如何趋避，绝不渲染玄虚。

---

## 直接这样开口用

- *“昨晚梦见家里老房子一面墙塌了，但人都平安出来，帮我按传统解梦看看”*
- *“凌晨梦见掉牙齿没流血，查查古书里怎么说，也结合最近这几天时令讲讲”*
- *“最近总梦见赶不上高铁，是不是太累了？用传统占梦帮我辨一下”*

> 本技能适合作为东方传统文化探索与日常省身参考；涉及身体明显不适或现实重大决定时，请务必以真实就医与客观判断为准。

---

<details>
<summary>安装方式与技术说明（点击展开）</summary>

### 典籍收录范围（总计 3,505 条公版与开源合规古籍）

- **《梦林玄解》**（647 条）：卷首理论、占繇三篇及 7 部 16 类梦占辞条
- **《断梦秘书》**（929 条）：中编子至申九类，保留原书（一）（二）（三）分注辨析
- **古本《周公解梦》**（952 条）：二十七类 951 句互证定本及卷首总诗
- **《古今图书集成·梦部》**（965 条）：第 144–152 卷汇考、总论、艺文、历代纪事与杂录外编
- **先秦两汉医家与道藏理论**（12 条）：《周礼·占梦》《潜夫论·梦列》《灵枢·淫邪发梦》《论衡·订鬼》及道藏解恶梦典籍

### 本地安装与校验

仅依赖 Python 3 标准库，无需安装第三方包：

```bash
git clone https://github.com/solplum/lzl-dream.git ~/.agents/skills/lzl-dream

# 软链接到你常用的 Agent
mkdir -p ~/.gemini/config/skills && ln -sfn ~/.agents/skills/lzl-dream ~/.gemini/config/skills/lzl-dream
mkdir -p ~/.codex/skills && ln -sfn ~/.agents/skills/lzl-dream ~/.codex/skills/lzl-dream
mkdir -p ~/.claude/skills && ln -sfn ~/.agents/skills/lzl-dream ~/.claude/skills/lzl-dream
```

校验典籍库与单元测试：

```bash
cd ~/.agents/skills/lzl-dream
python3 scripts/dream_query.py stats
python3 scripts/test_dream_query.py -v
```

> 相关姐妹项目：[high-confidence-mingli-skill](https://github.com/solplum/high-confidence-mingli-skill)（八字 / 紫微 / 七政三盘命理技能）、[fortune-observatory](https://github.com/solplum/fortune-observatory)（开源排盘观测网站）。本技能同时在 [solplum/lzl-skill](https://github.com/solplum/lzl-skill) 保留同步副本。

### 许可协议

[MIT License](./LICENSE)；公版典籍与开源参照语料出处详见 `references/corpus/manifest.json`。

</details>
