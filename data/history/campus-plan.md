# 历史方案：初版预览与校园拍摄、导入流程

> 历史参考：以下保留原提案的校园拍摄计划和初版 ResNet-18 流程，不描述当前 D 模型或已完成的网络评估。当前数量、划分与来源见[当前数据卡](../card.md)，成绩见[当前结果索引](../../results/README.md)。文中的命令从仓库根目录运行。

## 课程要求与原提案的区别

已于 2026 年 12 月 5 日核对老师的[项目说明](https://docs.google.com/document/d/1QMule2wOb4yniqbgf9v_C62bTR0ZupdodUKvXTs1sJM)和[报告模板](https://docs.google.com/document/d/13sxmUF9xswdfFQ2Jiuts1RwczepzD3Zq8H6rUlNbt2I)。老师明确允许从网上收集图片。最终评估集应由项目作者自行设计和整理，不能直接采用别人已为机器学习任务制作的 benchmark、Kaggle 数据集或同类现成数据集。训练可以使用现有资源，因此 TrashNet 仍可作为训练数据。

这两份文件没有规定必须亲自拍摄 500 张照片。200 张补充训练图、100 张验证图、200 张测试图，以及至少 100 件测试实物，来自原练习提案的计划。下表保留这些原计划目标，实际来源和数量应在最终报告中如实说明。

网上采集时，逐张记录原网页、作者或来源、采集日期、使用许可和材质标注依据，检查近重复图片，并保持同一物品或近似同款产品只出现在一个集合。选择能反映实际使用场景的图片；仅用白底商品图测试所得的结论，不能直接说明校园手机实拍的效果。

下文的 `campus` 目录、来源字段和拍摄指引沿用初版实拍方案。若改用网络采集，应相应补充来源记录和修改数据描述，避免把网络图片记作校园实拍。此说明尚未改变现有训练数据。

## Historical preview data

The initial ResNet-18 preview used **2,384 distinct images** from [TrashNet](https://github.com/garythung/trashnet) by Gary Thung and Mindy Yang. The public archive is a training source. Its images were taken largely against white posterboard. A campus photo may look very different. No independent campus performance is claimed.

| Material | Candidates | Training after filtering | Campus training goal | Campus validation goal | Campus test goal |
|---|---:|---:|---:|---:|---:|
| Paper | 594 | 594 | 40 | 20 | 40 |
| Cardboard | 403 | 403 | 40 | 20 | 40 |
| Plastic | 482 | 480 | 40 | 20 | 40 |
| Metal | 410 | 409 | 40 | 20 | 40 |
| Glass | 501 | 498 | 40 | 20 | 40 |
| Total | 2,390 | 2,384 | 200 | 100 | 200 |

The catch-all `trash` folder is excluded. Both copies of each byte-identical pair with conflicting labels are removed: glass115/metal91, glass176/plastic152 and glass389/plastic332. The five browser examples are taken from the public training pool. Never count them as evaluation samples.

## 拍摄与标注

1. 每张照片只拍一件以单一材质为主的物品。检查包装或实物，无法确认主材质的物品先放在集合外。不要把人脸、快递地址或学生证拍进去。
2. 普通薄纸、报纸和传单记为 `paper`。有明显挺度的纸盒或有瓦楞夹层的纸箱记为 `cardboard`。透明塑料和玻璃通过包装标志或实物核对。其他两类为 `plastic` 和 `glass`，罐头与铝罐为 `metal`。
3. 先分物品再拍照。测试集建议每类 20 件不同物品，每件拍 2 张，合计至少 100 件。每件拍简单背景和校园实景各一张，改变光线、角度并保持物品居中。验证集和训练集换其他物品。
4. `design` 代表同款包装，`item` 代表一件实物，两个编号都必须在项目中唯一对应各自的对象。同款产品和同一件实物的照片始终放在同一个集合。即使换了角度、揉皱或换了背景也沿用原编号。
5. 文件名用第一个下划线之前的内容记录场景，例如 `desk_01.jpg`、`cafeteria_02.jpg`。用 JPG、PNG 或 WebP。HEIC 先导出为 JPG。

## 导入照片

在仓库根目录和已激活的 Python 环境中执行。下面的文件名仅作示例，请换成实际照片路径。命令会复制照片，保留原文件。

```sh
python -m src.collect --split test --label glass --design green_jar --item glass_001 desk_01.jpg cafeteria_02.jpg
```

也可以按下列结构手动放置文件。有效集合为 `train`、`val`、`test`。每次更改或添加照片后，在训练前重新生成清单。

```text
data/campus/
  train/paper/newspaper_a/paper_001/desk_01.jpg
  val/metal/soda_red/metal_034/kitchen_01.jpg
  test/glass/green_jar/glass_001/desk_01.jpg
  test/glass/green_jar/glass_001/cafeteria_02.jpg
```

```sh
python -m src.prepare
```

The generated `data/manifest.csv` stores the relative path, class, split, source, design, item, condition and SHA-256. The validator rejects exact repeats involving campus images, reused IDs across splits, inconsistent labels and non-campus test records. Manually inspect near-duplicates and label quality. Hashes cannot detect a re-encoded photo or the same product assigned two unrelated IDs.

## Evaluation and access

Training can use public and campus training images. Use only campus validation photos to select hyperparameters. All final comparisons must use the same independent campus test photos. The code checks class coverage and requires at least two items per class for the group bootstrap. The proposed photo totals above are collection targets.

Campus photos, the generated manifest, intermediate weights and local experiment outputs are ignored by Git. Before submission, record actual split counts, collection dates, exclusions, permissions and limitations. Provide the course staff with the permitted dataset link or an updated private-data description. This file currently describes the preview and collection protocol, not a completed campus dataset.
