# 德州扑克数学原理与赢牌逻辑论文地图

调研日期：2026-05-17

## 核心结论

德州扑克的“赢牌逻辑”不是单一技巧，而是一组互相约束的决策原则：

- 用概率和 EV 决定一手牌是否值得继续。
- 用 range 而不是具体手牌建模对手。
- 用位置、牌面结构、下注尺度决定 equity 能不能实现。
- 用 bluff/value 的比例让策略不容易被 exploit。
- 用对手建模在参考 bot 或弱对手面前做 exploit。
- 用 CFR/subgame solving/self-play 逼近更稳健的 GTO 风格策略。

需要区分官方限制和本项目工程取舍：官方没有按算法名称禁止 GTO/CFR，提交包也可以用只读 `data/` 携带 CFR blueprint、神经网络权重或 equity table；但这些数据只能在 import 阶段读取，行动时仍必须 2 秒内返回。第一版 Fullhouse bot 暂不采用运行时完整 CFR/GTO solver，而是把这些论文中的思想压缩成轻量规则：preflop range、equity/pot-odds、board texture、risk control、opponent tendency。

## 推荐论文与资料

### 1. 基础扑克数学：EV、pot odds、outs、position

资料：

- MIT OCW, Poker Theory and Analytics：https://ocw.mit.edu/courses/15-s50-poker-theory-and-analytics-january-iap-2015/
- MIT Lecture 3, Basic Strategy PDF：https://ocw.mit.edu/courses/15-s50-poker-theory-and-analytics-january-iap-2015/b224c39d36b136343a739f53ee3c24f2_MIT15_S50IAP15_L3_Basic.pdf
- Mathematical Principles in Texas Hold'em Poker：https://tns.ewapub.com/article/view/20150

可转化的赢牌逻辑：

- EV 决策：`EV = Win% * WinAmount - Lose% * LoseAmount`。
- Pot odds：面对下注时，最低所需胜率约为 `call / (pot + call)`。
- Outs：flush draw 约 9 outs，open-ended straight draw 约 8 outs，gutshot 约 4 outs。
- Rule of 2 and 4：flop 到 river 粗略 `outs * 4%`，turn 到 river 粗略 `outs * 2%`。
- Position：后位更宽，前位更紧；盲注虽然便宜，但翻后位置差。

对 bot 的启发：

- `amount_owed > 0` 时先算 pot odds，再用 equity 决定 call/fold。
- `amount_owed == 0` 时强牌 value bet，中等牌 check，听牌 semi-bluff，空气牌少量 bluff。
- preflop hand range 根据 position 放宽或收紧。

### 2. GTO 与 regret minimization：让策略不容易被 exploit

论文：

- Zinkevich et al., Regret Minimization in Games with Incomplete Information, NeurIPS 2007：https://papers.nips.cc/paper/3306-regret-minimization-in-games-with-incomplete-information
- Lanctot et al., Monte Carlo Sampling for Regret Minimization in Extensive Games, NeurIPS 2009：https://papers.neurips.cc/paper/3713-monte-carlo-sampling-for-regret-minimization-in-extensive-games
- Tammelin, Solving Large Imperfect Information Games Using CFR+, 2014：https://arxiv.org/abs/1407.5042
- Bowling et al., Heads-up Limit Hold'em Poker is Solved, Science 2015：https://webdocs.cs.ualberta.ca/~bowling/publications/b2hd-15science.html

可转化的赢牌逻辑：

- 不完全信息游戏不能只用“当前看起来最强”的贪心策略。
- 策略应在每个 information set 中混合多种行动。
- 如果某个行动长期后悔值高，下次应提高它的概率。
- 自我对战可以逼近不容易被针对的均衡策略。

对 bot 的启发：

- 不要永远“有对子就下注、没对子就弃牌”。
- 同一类牌要有 value bet、check、bluff 的混合。
- Fullhouse 第一版可以用 match 结果做人工 regret tuning：某类 spot 亏得多，就降低该动作频率或收紧阈值。

### 3. Equity、range、抽象与实时求解

论文：

- Hawkin, Holte, Szafron, Automated Action Abstraction of Imperfect Information Extensive-Form Games, AAAI 2011：https://ojs.aaai.org/index.php/AAAI/article/view/7880
- Moravčík et al., DeepStack: Expert-Level Artificial Intelligence in No-Limit Poker, Science / arXiv 2017：https://arxiv.org/abs/1701.01724
- Brown, Sandholm, Safe and Nested Subgame Solving for Imperfect-Information Games, NeurIPS 2017：https://papers.nips.cc/paper/6671-safe-and-nested-subgame-solving-for-imperfect-information-games
- Brown et al., Deep Counterfactual Regret Minimization, ICML 2019：https://arxiv.org/abs/1811.00164

可转化的赢牌逻辑：

- No-limit poker 的下注尺度太多，需要 action abstraction：把无限多下注额压缩成几个代表尺度。
- DeepStack 的关键思想是：不完整求解整棵树，而是在当前局面做 depth-limited solving，用学习到的 value 估计叶子节点。
- Libratus/DeepStack 都强调 subgame solving：进入具体局面后重新细化策略。
- Deep CFR 用神经网络近似 CFR 行为，减少人工抽象的代价。

对 bot 的启发：

- 第一版不用求解大树，但可以固定几个下注尺度：1/3 pot、1/2 pot、2/3 pot、all-in。
- 每次行动只做当前局面的局部判断：equity、pot odds、board texture、stack-to-pot ratio。
- 用 Monte Carlo 估计 equity 时要限制样本数，优先保证 2 秒内稳定返回。

### 4. 超人 poker AI：架构级赢牌逻辑

论文与说明：

- Brown, Sandholm, Superhuman AI for heads-up no-limit poker: Libratus beats top professionals, Science 2018：https://doi.org/10.1126/science.aao1733
- Libratus IJCAI overview：https://www.ijcai.org/proceedings/2017/772
- Brown, Sandholm, Superhuman AI for multiplayer poker, Science 2019 / Pluribus PDF：https://noambrown.github.io/papers/19-Science-Superhuman.pdf
- Pluribus supplementary material：https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf
- CMU Pluribus news：https://www.cs.cmu.edu/news/2019/carnegie-mellon-and-facebook-ai-beats-professionals-six-player-poker

可转化的赢牌逻辑：

- Libratus：先预计算 blueprint strategy，再在局中做 nested subgame solving，最后用自我修补机制减少漏洞。
- Pluribus：六人 no-limit 中通过 self-play 训练 blueprint；多人扑克不能完全靠 heads-up GTO，必须处理多人底池和多人博弈。
- 这些系统追求长期不可被 exploit，而不是每一手都最大化短期 EV。

对 bot 的启发：

- 给 Fullhouse bot 建立“blueprint”思维：preflop range + postflop equity/pot odds + risk control。
- match 后做漏洞修补：找到大亏手牌类别，如 AK 过度 4-bet、弱两对在湿牌面跟太深，然后调阈值。
- 六人桌要更重视风险控制；多人底池中 top pair/two pair 的价值下降。

### 5. 对手建模与 exploit

论文：

- Southey et al., Bayes' Bluff: Opponent Modelling in Poker, UAI 2005 / arXiv：https://arxiv.org/abs/1207.1411
- Evolving Opponent Models for Texas Hold'em, IEEE CIG 2008：https://www.cs.utexas.edu/~ai-lab/pubs/poker-opp-models-08-CIG.pdf
- Auto-encoder neural network based prediction of Texas poker opponent's behavior, 2021：https://www.sciencedirect.com/science/article/abs/pii/S1875952121000434

可转化的赢牌逻辑：

- 对手不是固定均衡策略；弱对手有可利用倾向。
- Bayesian opponent model 把不确定性拆成两部分：牌局随机性和对手策略不确定性。
- 观察对手行动后更新对手 range 和 tendency，例如 VPIP、raise frequency、river aggression。

对 bot 的启发：

- Fullhouse 的 `match_action_log` 可以记录对手过去行动。
- 对 aggressor：减少边缘 bluff-catch，等待强牌诱捕。
- 对 passive/calling station：减少 bluff，扩大 value bet。
- 对 tight bot：扩大偷盲和小额 c-bet。

## 赢牌逻辑分类

### A. 赔率型逻辑

问题：现在跟注是否 +EV？

输入：

- `pot`
- `amount_owed`
- estimated equity
- implied odds / reverse implied odds

规则：

- `required_equity = amount_owed / (pot + amount_owed)`
- `equity > required_equity + margin` 才 call。
- 边缘牌在多人底池和湿牌面提高 margin。

适用：

- 面对下注时的 call/fold。
- 听牌是否继续。

### B. Range 型逻辑

问题：对手可能有什么牌，而不是他具体有什么牌？

输入：

- preflop 行动
- position
- bet size
- street
- showdown history

规则：

- UTG raise range 强于 BTN raise range。
- turn/river 大额 raise 通常强于 flop c-bet。
- passive bot 突然 raise，要大幅收紧 bluff-catch。

适用：

- 调整 equity。
- 判断 value bet 是否薄。
- 判断 bluff 成功率。

### C. 位置型逻辑

问题：我后面还有多少信息可以看？

规则：

- 后位扩大 open range 和 c-bet range。
- 前位减少 marginal call。
- 盲注防守可以因价格便宜略宽，但翻后要更谨慎。

适用：

- preflop range。
- flop c-bet / delayed c-bet。
- bluff 频率。

### D. 牌面结构型逻辑

问题：公共牌支持哪些强牌和听牌？

分类：

- Dry board：听牌少，小额 c-bet 效率高。
- Wet board：顺子/同花听牌多，价值牌要 protection，空气 bluff 减少。
- Paired board：三条/full house 风险存在；弱两对价值下降。
- Monotone board：没有同花 blocker 时少 bluff-catch。
- Straight-connected board：两对、top pair 容易被顺子压制。

适用：

- value bet sizing。
- protection bet。
- weak made hand 风控。

### E. Fold equity / bluff 型逻辑

问题：下注能否让足够多更好牌弃牌？

公式：

- 纯 bluff 最低弃牌率约为 `bet / (pot + bet)`。
- 如果有 draw，则 semi-bluff 的 EV = fold equity + 被跟注后的 equity。

规则：

- 少人、后位、dry board 更适合 bluff。
- 多人、湿牌面、calling station 少 bluff。
- bluff 要和 value bet 共享相似 sizing，避免太透明。

### F. Value / protection 型逻辑

问题：下注是为了从更差牌拿价值，还是让听牌付费？

规则：

- 强牌：大多数下注。
- 脆弱领先牌：湿牌面下注更大。
- 中等牌：倾向 check/call，控制底池。
- river thin value：下注尺度小，避免只被更好牌 call。

### G. 风险控制型逻辑

问题：这手牌是否会把 stack 放进低胜率 spot？

规则：

- AK preflop 很强，但面对满栈 all-in 不等于 AA/KK。
- top pair / overpair 在极湿牌面面对巨大 raise 要降权。
- 两对在 paired board 或四顺面不是绝对强牌。
- 多人底池中 one pair 和 weak two pair 价值明显下降。

### H. 均衡/GTO 型逻辑

问题：如果对手知道我的策略，我是否会被系统性 exploit？

规则：

- 需要混合策略，而不是固定动作。
- value 与 bluff 比例要随 bet size 调整。
- 不同手牌类别需要覆盖 bet/check/call/raise。
- 长期目标是降低 exploitability，而不是追逐单手最大收益。

### I. Exploit 型逻辑

问题：对手是否有明显错误，可以偏离均衡去获利？

规则：

- 对手太紧：多偷盲、多小额 bluff。
- 对手太松：少 bluff，多 value bet。
- 对手太激进：强牌 slowplay/trap，弱 bluff-catcher 少跟大注。
- 对手太被动：river 大注通常可信。

### J. 迭代调参型逻辑

问题：策略哪里长期亏钱？

方法：

- 跑 match。
- 回放大亏手牌。
- 分类亏损 spot。
- 调整阈值。
- 再跑 validator 和 match。

这正是轻量版 regret tuning：不用完整 CFR，也能把“后悔最多”的动作逐步修掉。

## 对当前 Fullhouse bot 的下一步建议

优先级最高：

1. 用 `match_action_log` 做 opponent profiling：统计每个对手的 raise/call/fold/aggression。
2. 给不同对手类型设置策略：tight、loose-passive、loose-aggressive、calling station。
3. 加 preflop range 表，减少手写 score 的误差。
4. 给 river 增加 blocker 逻辑：有关键同花/顺子 blocker 时更敢 bluff 或 bluff-catch。
5. 记录 match 回放中的亏损 spot，继续做人工 regret tuning。

不建议第一版就做：

- 运行时完整 CFR/GTO solver。
- 大型神经网络。
- 行动时读取大文件；官方 `data/` 只能在 import 阶段读取。
- 高样本 Monte Carlo。
- 复杂到可能超过 2 秒限制的实时 tree search。

## 参考资料清单

- MIT Poker Theory and Analytics：https://ocw.mit.edu/courses/15-s50-poker-theory-and-analytics-january-iap-2015/
- MIT Basic Strategy Lecture：https://ocw.mit.edu/courses/15-s50-poker-theory-and-analytics-january-iap-2015/b224c39d36b136343a739f53ee3c24f2_MIT15_S50IAP15_L3_Basic.pdf
- Regret Minimization in Games with Incomplete Information：https://papers.nips.cc/paper/3306-regret-minimization-in-games-with-incomplete-information
- Monte Carlo Sampling for Regret Minimization in Extensive Games：https://papers.neurips.cc/paper/3713-monte-carlo-sampling-for-regret-minimization-in-extensive-games
- CFR+：https://arxiv.org/abs/1407.5042
- Heads-up Limit Hold'em Poker is Solved：https://webdocs.cs.ualberta.ca/~bowling/publications/b2hd-15science.html
- DeepStack：https://arxiv.org/abs/1701.01724
- Libratus DOI：https://doi.org/10.1126/science.aao1733
- Libratus IJCAI overview：https://www.ijcai.org/proceedings/2017/772
- Safe and Nested Subgame Solving：https://papers.nips.cc/paper/6671-safe-and-nested-subgame-solving-for-imperfect-information-games
- Pluribus paper：https://noambrown.github.io/papers/19-Science-Superhuman.pdf
- Pluribus supplementary material：https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf
- Deep CFR：https://arxiv.org/abs/1811.00164
- Bayes' Bluff：https://arxiv.org/abs/1207.1411
- Automated Action Abstraction：https://ojs.aaai.org/index.php/AAAI/article/view/7880
