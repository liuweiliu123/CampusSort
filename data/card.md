# CampusSort：当前 D 模型的数据说明

网页当前运行 **D：EfficientNetV2-S + RBF**。它使用 2,571 张训练图片和 58 张验证图片；已报告的探索性评估包含 257 张普通网络图片。当前没有独立校园实拍测试成绩。

## 当前数据与用途

| 类别 | 训练 | 验证 | 测试 |
|---|---:|---:|---:|
| paper（纸张） | 596 | 17 | 59 |
| cardboard（纸板） | 407 | 8 | 41 |
| plastic（塑料） | 530 | 10 | 47 |
| metal（金属） | 484 | 10 | 50 |
| glass（玻璃） | 554 | 13 | 60 |
| 合计 | **2,571** | **58** | **257** |

训练图片由 **2,315 张经过筛选的 TrashNet 图片**和 **256 张补充训练图片**组成。验证和测试图片来自逐张整理的普通网页，包括 Flickr、Wikimedia Commons、博物馆网页等，未使用现成 ML 数据集来填充评估集。

以下记录定义当前实验，历史图库的文件夹名称不能代替它们：

- [逐图数据清单](../experiments/web_evaluation/data/collection.csv)：来源、标签、用途、图片哈希及分组。
- [来源与许可补充记录](provenance/README.md)：补充 23 条记录的作者／许可依据，纠正两处图片许可适用对象；署名及许可读取时以补充表为准，原实验清单保持冻结。
- [逐类别数量](../experiments/web_evaluation/data/split_counts.csv)和[数据协议](../experiments/web_evaluation/data/protocol.json)。
- [图库与实验用途映射](../datasets/experiment_membership.csv)：将原始图库的图片编号、原标签映射到修正后的标签和用途。
- [审查决定](../experiments/web_evaluation/data/review_decisions.json)和[逐图修正记录](../experiments/web_evaluation/data/revision_audit.csv)。

## 筛选、标注与集合隔离

任务是识别单件主要材质明确的物品。普通薄纸、报纸和传单标为 paper，硬纸盒和瓦楞纸箱标为 cardboard；其余类别为 plastic、metal、glass。主体无法判断、人物或场景为主、插画等图片按已有规则排除。可识别实物上的印刷标签不自动改变主体类别。

当前实验纠正了一张纸盒的标签，排除了七张不合格测试图，并依据规范化作者、已审查的产品系列和既有设计分组清理跨集合重叠。冲突时保留原测试用途，其次保留验证用途，移除较低优先级记录；旧测试图片没有转入训练或验证。

测试集有 **201 个作者／产品连通分组**。这些分组用于控制图片间的相关性，不能解释为已经核实的 201 件独立实物；未识别的产品关系仍可能存在。完整依据见[当前实验数据卡](../experiments/web_evaluation/data/card.md)。

## 模型选择与结果口径

D 的选择使用训练集与验证集，共比较原 B 模型和 14 个新候选。选定模型及数据配置在此次测试推理前锁定。由于验证和测试结果在此前工作中已经被查看，75.49% 准确率和 0.7459 Macro-F1 属于**已查看网络测试集上的探索性复评**，不是新盲测，也不代表校园实拍准确率。

网页的五张示例图来自公开训练图片，仅用于功能演示和导出一致性检查。当前模型、结果和复现步骤见 [D 实验记录](../experiments/web_evaluation/optimization/README.md)及[结果索引](../results/README.md)。

58 张验证图用于比较 15 个候选，每类仅 8–17 张，不能排除选择过拟合。[独立评估规范](../experiments/independent_evaluation/README.md)已单独声明模型、采集和统计规则，但新数据与新评估均尚未执行。

## 课程要求与历史方案

老师的[项目说明](https://docs.google.com/document/d/1QMule2wOb4yniqbgf9v_C62bTR0ZupdodUKvXTs1sJM)允许自行整理普通网络图片作为评估数据，也允许训练使用已有资源；最终评估不能直接采用别人为 ML 任务整理的现成数据集。[报告模板](https://docs.google.com/document/d/13sxmUF9xswdfFQ2Jiuts1RwczepzD3Zq8H6rUlNbt2I)要求说明实际数据来源、采集和划分过程。

500 张实拍图片（200 训练、100 验证、200 测试）和至少 100 件测试实物来自原提案计划，并非统一课程数量要求。初版 ResNet-18 预览曾使用 2,384 张 TrashNet 图片；这个数值属于历史预览，不是当前 D 的训练数量。

原拍摄、标注与导入步骤保存在[历史校园采集方案](history/campus-plan.md)。根目录 `src/` 和 `configs/default.json` 对应该历史流程；当前已完成的网络实验位于 `experiments/web_evaluation/`，D 的优化流程位于其 `optimization/` 子目录。

## 数据访问与复现

[图库索引](../datasets/README.md)提供已提交图片和来源清单。598 张候选图库包含验证／测试图片，不能整体作为训练集；应按用途映射重建当前划分。公开训练图片由固定版本的 TrashNet 归档恢复，逐图校验步骤见[复现说明](../experiments/web_evaluation/README.md#reproduce-and-verify)。

仓库保持私有。提交时提供可供课程评分者访问的代码和数据链接；若数据不能共享，应按课程要求提供相应数据说明。当前网页只在本地处理用户照片。
