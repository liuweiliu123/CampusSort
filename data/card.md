# CampusSort data card and collection guide

## Current data

The shipped preview uses **2,384 distinct images** from [TrashNet](https://github.com/garythung/trashnet) by Gary Thung and Mindy Yang. The public archive is a training source. Its images were taken largely against white posterboard. A campus photo may look very different. No independent campus performance is claimed.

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
