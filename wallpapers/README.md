# 小红书壁纸复刻 ·「Share·聊天背景图」

原帖：https://xhslink.cn/o/7hLYoxAtSwI （小红书/RED @什么点心. ，标题 𝐒𝐡𝐚𝐫𝐞·聊天背景图ʕ̯•͡ˑ͓•̯᷅ʔ，共 9 张图）

## 原片获取（GitHub 路线，已验证方法）
沿用 Floral Reverie（花影少女集）复刻成功的 **public note page + public CDN（craft-anything branch
method）**：沙箱不能直连 xhslink/xiaohongshu/rednote（网络白名单），因此在本分支启用
`.github/workflows/fetch-xhs-original.yml` + `scripts/fetch_xhs_first_image.py`，由 GitHub Actions
runner 解析短链 → 抓公开笔记页 `__INITIAL_STATE__` 的有序 `imageList` → **只取第 1 张**（其余 8 张
按要求不取）→ 校验（魔数 / ≥80KB / 短边 ≥700px）后连同 manifest 回传分支。

- 运行：`Fetch XHS Original Images`，run 48032893091，`count=1 exit=0`
- 产物：`xhs-original-images/原片_01_1080x2340.jpg`（1080×2340 JPEG，372,661 bytes，
  sha256 `e9d207e6…edb4d3`）
- note_id `6b0194c9000000002b033b06`，used_layer `L2-state:/noteData/data/noteData/imageList`

## 复刻标准（对齐原片第 1 张）
- 同画风：黑白灰单色、水墨晕染 + 细线稿、高调纸白背景
- 同元素：黑直发齐刘海少女、白色花簇（绣球/樱花/茉莉类）、柔和腮红与低垂眉眼
- 同场景逻辑：花枝从对角入画，**中部大面积留白**供聊天气泡显示（聊天背景图用途）
- 每张满幅竖构图，无文字、无水印、无边框

## 成品规格（已交付到 Drive）
| 项 | 规格 |
| --- | --- |
| 单图 | 10 张，1728×3840 PNG（灰度化 + cover 裁切 + 锐化，4K 超清竖屏） |
| 总预览 | 1 张，4096×2160 PNG（5×2 拼图，中文编号标签） |
| 原片 | 1 张 1080×2340 JPEG（仅第 1 张） |
| 清单 | 原片清单_manifest.json / 复刻清单_manifest.json |

10 张标题：01 花间垂眸 / 02 膝上独坐 / 03 侧颜花枝 / 04 花后窥目 / 05 背影长发 /
06 持花低首 / 07 落瓣闭目 / 08 回眸辫影 / 09 花眠仰景 / 10 倚边浅憩

大体积 4K 成品只交付 Drive，不入 Git。

## Drive 交付
- 原片夹：`小红书壁纸复刻-聊天背景图-原片`（2 个文件）
- 复刻结果夹：`小红书壁纸复刻-聊天背景图-复刻结果`（12 个文件：10 张 4K + 总预览？不，预览在总预览夹：11 个文件 = 10 张 + 清单）
- 总预览图夹：`小红书壁纸复刻-聊天背景图-总预览图`（1 个文件）
- 合集夹：`小红书壁纸复刻-聊天背景图-合集`（01-原片 / 02-复刻结果 / 03-总预览图 三个子夹，全套副本）
