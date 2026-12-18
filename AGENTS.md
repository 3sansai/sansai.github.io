# 博客和减脂日志

- 使用 hexo 源码分支。master 保留历史静态站点，禁止向 master 部署。
- 这是公开仓库。仅提交用户明确同意公开的信息，避免上传原图、私人备注或凭据。推送或合并到 hexo 后 GitHub Actions 将自动发布到 blog.3sansai.fun。
- 本仓库只处理用户明确批准公开的更新，编辑 source/_posts/fat-loss-log.md。原始记录只保存在独立私有仓库，不要复制原始文件和私有看板。以北京时间确定日期，先查重，每日汇总每天一行，逐餐记录按日期排序。按原文保留分量，明确标记估算，未知填 —。不要把未记录写成未吃。沿用日志中的记录规则。
- 修改后运行 npm run sync:fat-loss 和 npm run check:fat-loss（只需 Python 3 和 npm）。检查并一起提交source/_posts/fat-loss-log.md 和 source/downloads/fat-loss-dashboard.html 的变动。同步不依赖本地 money 目录。
- 需要完整构建时运行 npm ci 和 npm run build。发布前同步远端，禁止强推。若云端只能创建 PR，目标选择 hexo，合并后检查 Hexo Pages 和线上 deployed-revision.txt。未验证上线时请说明。
