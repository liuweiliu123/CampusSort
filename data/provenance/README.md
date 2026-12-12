# 来源与许可补充记录

复核日期：2026-12-11（America/Chicago）。本页补充当前实验验证／测试清单中 **7 条空作者、17 条空许可链接，共 23 条不同图片记录**。

当前署名和许可应同时读取[逐图补充表](author_license_addendum.csv)和[原始实验清单](../../experiments/web_evaluation/data/collection.csv)，以 `source_id` 与 `sha256` 双键关联。补充表的 `resolved_*` 字段取代对应旧署名／许可表述；`original_*` 字段保留原记录。没有通过猜测填补未知信息。

原清单、图片、划分、标签、分组、模型及实验结果均保持原样，避免使已完成实验的输入哈希失效。[复核摘要](review.json)保存原清单和补充表的 SHA-256、数量与身份重叠检查结果。原始 ZIP 和图库 manifest 属于历史快照；分享这些图片时应同时提供本补充表，不能只引用其中旧的许可列。

## 7 条空作者的处理

| 记录 | 当前署名／来源 | 核查结论 |
|---|---|---|
| web:193 | Wellcome Library, London / Wellcome Images | 图片元数据明确给出署名；纸袋设计者仍未确认。 |
| web:992 | Schwarz Bruce / The Metropolitan Museum of Art | 图片元数据的 Artist 字段给出摄影署名；不是瓶子的制造者。 |
| web:1316 | Auckland Museum | 许可模板明确要求该机构署名；具体摄影者未确认。 |
| web:1172 | 作者未知；机构来源为 Museo Egizio | 这张具体文件没有作者元数据；不套用同一物品另一张照片的作者。 |
| web:1258 | 作者未知；来源为 Rawpixel → Free-Images.com | 已核实页面的 CC0 声明，但未找到个人作者。 |
| web:1286 | 作者未知；原记录来源为 Rawpixel | 本次无法读取原页面；原 CC0 标记保留为未重新核实。 |
| web:751 | 作者未知；原记录来源为 Rawpixel | 本次无法读取原页面；原 CC0 标记保留为未重新核实。 |

因此，原 7 条中 **3 条补上可核实的署名或机构署名，4 条明确标为 Unknown**。另有 `web:33`、`web:52`、`web:762` 原先填写的 `self scanned` / `Self Scnned` / `Self Scanned` 不能识别扫描者，也明确标为未知；原文字仍保留。其余原有署名可能指物品制造者或机构，未一律改称摄影者。

## 17 条缺少许可链接的处理

每条均补充了许可或具体依据链接。15 条保留来源页的公有领域声明，并记录其具体模板（例如 PD-self、PD-USFWS、PD-US-expired、PD-Art），链接到带版本号的 Commons 页面。公有领域不等于 CC0，不凭空给这些图片添加 CC0 许可；地域、作品和扫描件的条件也不混为一谈。

另外 **2 条需要纠正许可适用对象**：

| 记录 | 更正 | 署名及依据 |
|---|---|---|
| web:193，Bile Beans 纸袋 | 纸袋设计标记为公有领域，但项目所用扫描图片为 **CC BY 4.0**。 | Wellcome Library, London / Wellcome Images；[具体文件记录](https://commons.wikimedia.org/w/index.php?oldid=1244377851)、[许可](https://creativecommons.org/licenses/by/4.0/)。 |
| web:1008，可口可乐玻璃瓶 | 商标的 PD-text-logo 标记不覆盖整张照片；照片为 **Free Art License 1.3**。 | Ralf Roletschek，2015-09-26；[具体文件记录](https://commons.wikimedia.org/w/index.php?oldid=1302253982)、[许可全文](https://artlibre.org/licence/lal/en/)。 |

`web:1244` 和 `web:1545` 的页面同时提供公有领域依据和 CC BY 2.0，补充表保留两者。`web:751`、`web:1286` 原本有 CC0 链接，但本次页面无法读取，仍明确标为 **unverified_source_unavailable**；一个通用许可链接本身不能证明某张图片采用了该许可。

复核仅增加记录，没有编辑图片。项目使用的网络缩略图或衍生图片地址保存在原清单 `image_url` 中。分享需署名的图片时，应保留作者／机构、具体来源、相应许可和已有变换说明；FAL 图片及其改作遵循所链接的 FAL 条款。

## 证据与评估限制

Commons 记录根据官方 API 返回的具体文件版本、许可段及图片元数据核查；CSV 保存 `evidence_revision` 和永久页面链接。Rawpixel 可读取的页面及其上游链接也逐条记录。`verified_source_*` 仅表示核实到了来源的声明，不表示对所有地区作出了独立法律判断。

新增的 Wellcome、Schwarz Bruce、Auckland Museum 署名与当前清单的已知作者做了规范化跨集合检查，未发现新匹配；同时检查了这些名称的可见别名。未知作者、机构来源和未识别的同物品照片仍不能证明彼此独立。原来的 201 个测试分组及置信区间保持历史计算口径；此次来源复核不会把已查看的测试集变成新的盲测。
