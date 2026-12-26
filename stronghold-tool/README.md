# 卫戍协议工具

Vue 3、TypeScript 与 Vite 构建的《明日方舟》“卫戍协议·规程”辅助工具。

## 开发

```powershell
pnpm install
pnpm dev
```

## 生成干员头像图集

页面从一张无损 WebP 图集裁切并展示干员头像。原始 PNG 或 `src/data/operators.csv` 中的干员代号及顺序发生变化后，需要重新生成并提交图集与坐标清单：

```powershell
python -m pip install -r scripts/requirements.txt
pnpm generate:operator-atlas
```

生成器仅收录 CSV 引用的头像，要求每张源图均为 `180×180`，并会拒绝缺图或重复的干员名称。`pnpm test` 会通过 SHA-256 摘要检查已提交的图集是否过期。

手填“优先级”请编辑[知识库的干员数据库](../knowledage-base/tables/operators.csv)。需要同步到工具的数据副本时，将该表复制到 `src/data/operators.csv` 即可。

## 验证

```powershell
pnpm test
pnpm build
```
