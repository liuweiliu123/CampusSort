# CampusSort 最终报告

按老师的 [报告模板](https://docs.google.com/document/d/13sxmUF9xswdfFQ2Jiuts1RwczepzD3Zq8H6rUlNbt2I/edit) 和 [评分标准](https://docs.google.com/document/d/1QMule2wOb4yniqbgf9v_C62bTR0ZupdodUKvXTs1sJM/edit?tab=t.j02bl494fnxz) 整理，核对日期为 2026-12-12。

- [英文报告 Word 可编辑版](final_report.docx)
- [英文报告 PDF 版](final_report.pdf)
- [项目视频与网页演示（Illinois Media Space，5 分 10 秒）](https://mediaspace.illinois.edu/media/t/1_we4rx4uh)

Word 和 PDF 第 9 页均有可点击的视频链接，无需登录学校账号即可观看。视频在 4 分 58 秒展示了网页对上传图片的预测结果（Plastic）和五种材质的分数。模型评估结果见第 6–8 页。

## 评分项与 PDF 页码

页码按当前 10 页 PDF 计算。Gradescope 标页时可使用下表；修改 Word 后重新导出 PDF，需要再次核对页码。

| 老师的栏目 | 分值 | PDF 页码 | 已整理的内容 |
| --- | ---: | --- | --- |
| Group members | — | 1 | 四位成员英文姓名与 NetID；保留模板评分摘要 |
| Problem Description | 15 | 2 | 动机、目标用户、使用场景、输入输出和五类分类任务 |
| ML Approach | 40 | 3–4 | A/B/C/D 方法、训练和选择过程、参数、浏览器 ONNX 实现 |
| Data | 40 | 5 | 数据来源、各类样本数、划分、标注和来源审查、仍未知的字段 |
| Experiments & Analysis | 40 | 6–8 | 验证集选择、四模型结果、配对区间、类别取舍、混淆矩阵、结论和复现检查 |
| Video | 30 | 9 | Illinois Media Space 视频链接、时长和网页演示时间点 |
| Acknowledgments / Attribution | 检查项 | 10 | 代码和数据链接、外部资源、AI 辅助说明、分工和贡献均等声明 |

模板列出的可得分合计为 165 分，目标分为 150 分；本表只映射报告内容，不预估最终得分。

## 实验依据

报告依据 [6b54bfb](https://github.com/liuweiliu123/CampusSort/tree/6b54bfb2a6430a3c29ee7f3b76bebc770b4cc563) 中已经完成的实验，正文证据链接固定到该版本。本次没有新增数据或重新训练。

- 训练集 2,571 张，验证集 58 张，测试集 257 张，五个类别均有覆盖。
- D 在保留测试集上准确率为 **75.49%**，Macro-F1 为 **0.7459**；结果来自保存的逐图预测记录。
- 明确报告纸板和金属召回率下降，保留验证集复用、测试结果此前已被查看、单次种子等限制，将结果称为探索性复评。
- 原提案的 Macro-F1 ≥ 0.80、各类召回率 ≥ 0.70 尚未达成；这些是项目目标，并非老师规定的统一及格线。

## 提交前还需完成

1. 全组通读并确认报告，特别是本人分工和对实验的理解。
2. 核对正式幻灯片和录制过程是否符合课程禁止用 AI 生成视频或幻灯片的要求。视频时长需在 5–6 分钟内，包含演示。
3. 按照[本学期课程大纲第 3 页](https://courses.grainger.illinois.edu/CS441/fa2026/cs441_aml_syllabus.pdf#page=3)的代码分享限制，仓库保持私有。提交前确认阅卷教师或助教能打开报告中的代码、数据和结果链接。
4. 每组在 Gradescope 提交一次，加入全部四位组员，并关联对应页面。课程公布的截止时间为 2026-12-13（周日）11:59 pm，不可使用 late days。以课程系统显示时区为准。

报告保留了原模板的全部栏目、提示、原始页边距和字体；新增六张原生可编辑数据表。Word 导出的 10 页 PDF 已逐页检查，没有空白页、被截断的文字或拆开的数值表。正文超出原模板的空白答题框时自然扩展页数；课程给出的视频时长限制不适用于报告页数。
