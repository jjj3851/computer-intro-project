# 贡献指南

欢迎参与本项目贡献，提交前请遵守下面协作规范。

## 1. 分支命名规范
新建分支统一使用分类/内容的形式，示例：
- `docs/xxx`：文档修改、新增说明文件
- `feat/xxx`：新增功能
- `fix/xxx`：bug 修复
- `test/xxx`：测试相关
- `refactor/xxx`：代码重构

不允许直接在 `main` 分支上开发。

## 2. 提交信息规范
格式：`type: 简短描述`
type 可选：
- `docs`：文档更新
- `feat`：新增功能
- `fix`：修复问题
- `test`：测试代码
- `refactor`：重构
- `chore`：工程、配置、许可证等杂项

示例：test: 补充八进制前缀断言

## 3. PR 流程
新建分支开发 → push 到远程分支 → 发起 PR → 等待他人审查 → 禁止自审自合。

## 4. 合并冲突处理
1. 执行 `git pull origin main --no-rebase`
2. 识别冲突标记：`<<<<<<< HEAD`、`=======`、`>>>>>>> 分支名`
3. 在 VS Code 中选择 `Accept Incoming`
4. 保存文件，依次执行 `git add`、`git commit`、`git push`
