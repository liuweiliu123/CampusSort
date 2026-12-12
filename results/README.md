# CampusSort：当前结果与历史记录索引

网页当前使用 **D：EfficientNetV2-S + RBF**。当前成绩来自同一组 257 张普通网络测试图片，属于已查看测试集上的探索性复评；不是新盲测，也不是校园实拍准确率。

## 当前有效结果

| 模型 | 准确率 | Macro-F1 | 对应实验 |
|---|---:|---:|---|
| A：冻结 ResNet-18 特征 + kNN | 53.31% | 0.5281 | 审查修正后的 A/B/C |
| B：公开及补充数据训练的 ResNet-18 | 60.31% | 0.5917 | 审查修正后的 A/B/C |
| C：仅公开数据训练的 ResNet-18 对照 | 51.75% | 0.5110 | 审查修正后的 A/B/C |
| **D：验证集选出的 EfficientNetV2-S + RBF** | **75.49%** | **0.7459** | 后续优化，网页当前部署 |

完整方法、候选搜索与限制分别见 [A/B/C 实验记录](../experiments/web_evaluation/README.md)和 [D 优化记录](../experiments/web_evaluation/optimization/README.md)。

| 当前文件 | 用途 |
|---|---|
| [D 验证搜索与选择](../experiments/web_evaluation/optimization/validation.json) | 全部 15 个候选的验证结果及选定配置 |
| [A/B/C/D 指标](../experiments/web_evaluation/optimization/results/metrics.json) | 准确率、Macro-F1、每类指标、混淆矩阵和 D 与基线的配对区间 |
| [逐图预测](../experiments/web_evaluation/optimization/results/predictions.csv) | 同一测试图片上的真实标签与 A/B/C/D 预测 |
| [混淆矩阵图](../experiments/web_evaluation/optimization/results/confusion.png) | 四个模型的分类结果；行是真实类别，列是预测类别 |
| [D 运行记录](../experiments/web_evaluation/optimization/run.json) | 环境、源代码及输入输出哈希、执行过程 |
| [网页部署元数据](../docs/model.json) | 当前 D 模型名称、384 像素输入、类别顺序、权重校验值及评估口径 |

## 统计与解释

所有当前比较使用同样的 257 张图片。2,000 次配对 bootstrap 对完整的 201 个作者／产品分组重采样，保留跨材质的分组关系，不按类别拆分同一分组。D−B 的 Macro-F1 差为 +0.1542，边际 95% 区间为 [+0.0892, +0.2202]；这些区间描述给定模型下该样本的变动，不包含训练随机种子、重复研究或验证选择的不确定性。

模型选择在 58 张验证图上比较了 15 个候选，每类仅 8–17 张验证图，仍存在选择过拟合风险。测试结果此前已经被查看；即使 D 在此次测试推理前锁定，也不能把旧测试集称为新盲测，或把上述区间解释为涵盖全部选择过程的确认性结论。

[后续独立评估规范](../experiments/independent_evaluation/README.md)已记录冻结 B、D 的文件哈希、采集／去重规则及主比较。**新数据尚未采集，独立评估尚未执行**，没有新的准确率可报告。

原提案目标为 Macro-F1 ≥ 0.80 且每类召回率 ≥ 0.70，目前未达到。这些是项目目标，不是老师规定的统一及格线。后续独立评估需要另行锁定模型、数据采集规则和评估流程，不应覆盖本次结果。

## 历史记录与根目录流程

- 根目录 [preview.json](preview.json)仅记录**初版 ResNet-18 预览**的训练损失。它没有独立测试成绩，也不是当前 D 的训练或评估记录。
- [初次网络实验归档](../experiments/web_evaluation/archive/README.md)保留修正前的代码、数据记录、Kaggle 执行 notebook 和结果，其中包含已被修正的问题。
- 根目录 `src/train.py`、`src/evaluate.py` 所生成的 `results/validation.json`、`results/final/` 对应[原校园实拍方案](../data/history/campus-plan.md)，不是上述 D 结果的位置。当前没有完成该校园评估。

网页部署可通过 `npm run deploy:model` 恢复已记录的 D 导出。实验数值、逐图预测和原运行哈希应保持完整；补充说明放在文档或独立记录中，不能将旧结果改写为新实验。
