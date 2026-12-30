# 前端（fronted）

Vue 3 + Vite + TypeScript + Vue Router + Pinia + Axios + Element Plus + ECharts。

## 安装依赖

```bash
cd fronted
npm install --registry=https://registry.npmmirror.com
```

## 启动开发服务器

先按 `backend/README.md` 启动后端（http://localhost:8000），再执行：

```bash
cd fronted
npm run dev
```

访问 http://localhost:5173 。`vite.config.ts` 已配置 `proxy`：`/api` → `http://localhost:8000`（后端同时配置了 CORS 允许 `http://localhost:5173`）。

## 构建与类型检查

```bash
npm run build   # vue-tsc 类型检查 + vite 构建
```

## 页面

| 路由 | 说明 |
|------|------|
| `/login`、`/register` | 登录 / 注册（注册成功自动登录） |
| `/topics` | 题目列表：难度筛选、分页、已作答与最高分标记 |
| `/write/:topicId` | 写作页：题目要求、实时字数统计与范围校验、提交批改（60 秒超时提示） |
| `/essays/:essayId` | 批改结果页：总分与等级、五维得分、逐句错误、评语、改写范文、同题稿次切换、继续修改、失败重试 |
| `/dashboard` | 学习看板：统计卡片、总分趋势折线图、五维雷达图、错误类型分布、最近批改、空状态 |
| `/admin/topics` | 题目管理（仅管理员）：全局默认模型设置 + 题目新增/编辑/下架/上架 |

登录态：`token` 与 `user` 存 `localStorage`（`ew_token` / `ew_user`），axios 自动带 `Authorization: Bearer`；401 自动清除并跳转登录页；路由守卫拦截未登录与非法访问 `/admin/*`（学生自动重定向回题目列表）。
