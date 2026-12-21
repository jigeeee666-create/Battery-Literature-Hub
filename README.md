# BATT｜电池文献图谱

多主题电池文献库。使用 React、TypeScript、Vite、Tailwind CSS 和 shadcn/ui 构建。

## 已实现

- 电池体系、研究部件、具体对象、改性策略、性能工况五维组合筛选
- 根据研究部件动态更新对象与策略选项
- 一篇论文对应多个主题，DOI 唯一主记录
- 真实文献题录、中文题名、中文简读和分类依据
- 关键词搜索、排序、加载更多、热门标签、期刊快捷检索
- 收藏、文献详情、人工编辑与审核状态
- 通过 Crossref 真实读取 DOI 题录，并进行可解释的规则初筛
- 导出当前筛选结果为 CSV
- 桌面与手机自适应布局
- 每日检索 OpenAlex、Europe PMC、Crossref，跨库去重并写回网站数据
- 可配置 OpenAI 兼容接口生成中文题名、简读并辅助分类；无 AI 或缺摘要时诚实标记待审核

## 运行

```bash
npm install
npm run dev -- --port 7100
```

构建与预览：

```bash
npm run build
npm run preview -- --host 0.0.0.0 --port 7100
```

代码检查：

```bash
npm run lint
```

## 数据与分类

- `public/data/papers.json`：网站的唯一文献主数据。当前含 24 篇用于界面与多标签分类测试的真实文献。
- `public/data/update-status.json`：最近检索时间、检索窗口、新增数量、AI 与各来源运行状态。
- `scripts/topics.json`：14 个检索主题、各数据库查询式及允许的分类词表。可按需要增删主题。
- `scripts/literature_rules.py`：可解释的题名／摘要初筛规则。
- `scripts/daily_update.py`：三库检索、DOI 合并、证据门槛、人工记录保护、AI 简读及原子写回。
- 已有 DOI 整记录保留，每日任务不会用自动结果覆盖人工题名、简读或标签；新文献先标记为“待审核”。
- 自动分类只依据题录，不冒充全文语义审校。AI 输出只能使用词表内标签，不补充题录之外的实验数值。

## 每日自动更新

工作流：`.github/workflows/daily-literature.yml`。

- 香港时间每天 07:17 运行（UTC 23:17）；GitHub 调度可能略有延迟。
- 默认回看最近 3 天，减少数据库延迟收录造成的漏检。
- 每个主题、每个来源默认最多读取 20 条；每天最多新增 30 篇，可在 `topics.json` 调整。
- 一个来源失败时继续使用其他来源；全部失败则不覆盖数据并让工作流报错。
- 更新后自动提交 `papers.json` 与 `update-status.json`，再构建并部署 GitHub Pages。

### GitHub 接入

1. 将本目录作为 GitHub 仓库根目录上传。
2. 在仓库 **Settings → Pages** 将 Source 设为 **GitHub Actions**。
3. 在 **Settings → Secrets and variables → Actions** 配置下列项目。
4. 打开 **Actions → Daily literature update and GitHub Pages deploy → Run workflow** 做首次手动验证。

Secrets：

| 名称 | 必需性 | 用途 |
| --- | --- | --- |
| `OPENALEX_API_KEY` | 可选、建议 | 提高 OpenAlex 独立每日额度；基础检索也支持无 Key |
| `AI_API_KEY` | 自动生成中文简读时必需 | Kimi API 密钥，在 Kimi 开放平台创建；不应写进代码或仓库 |

Variables（均有默认值，通常无需配置）：

| 名称 | 必需性 | 默认值／说明 |
| --- | --- | --- |
| `AI_BASE_URL` | 可选 | 默认 `https://api.moonshot.cn/v1` |
| `AI_MODEL` | 可选 | 默认 `kimi-k3.1-pro` |
| `AI_RESPONSE_JSON` | 可选 | 默认 `1`；接口不支持 JSON mode 时设为 `0` |
| `CROSSREF_MAILTO` | 可选、建议 | Crossref polite pool 联系邮箱 |

只需配置 `AI_API_KEY` 即可使用 Kimi；`AI_BASE_URL` 和 `AI_MODEL` 可留空。未配置密钥时，检索与写回仍会运行，但新条目保留“待中文审校”，不会生成虚构中文内容。

### 本地运行更新

以下命令会真实请求数据库并改写 `public/data/`：

```bash
python scripts/daily_update.py --no-ai --max-per-query 5 --max-new 10
```

只读连通性检查，不写数据：

```bash
python scripts/smoke_sources.py
```

自动化测试：

```bash
python scripts/test_daily_update.py
```

## 浏览器验证

在构建版本预览服务运行于 7100 端口时执行：

```bash
node scripts/verify.mjs
```

脚本使用本机 Chrome，覆盖桌面与 375px 手机视口，检查搜索、动态筛选、收藏、编辑、真实 DOI 导入、CSV 导出、控制台错误、404 和横向溢出。验证结果与截图写入 `verification/`。

## 当前边界

- 收藏、浏览器内人工修改和 DOI 添加仍只保存在当前浏览器的 `localStorage`，不会自动同步到 GitHub；仓库级人工修订应直接修改 `public/data/papers.json`。
- GitHub 自动流程已写入项目，但只有上传仓库、启用 Pages 并成功运行工作流后，线上定时更新才算正式生效。
- Europe PMC 的学科覆盖与 Crossref 的摘要完整度有限；三库并查可以改善覆盖，但不等于 Web of Science 或 Scopus 全量检索。
