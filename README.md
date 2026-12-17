# 人才订阅
解压后把 feed.py 和 .github/workflows/feed.yml 保持目录结构放在 GitHub 新仓库根目录，默认分支。公开仓库会公开筛选关键词。Settings → Pages → Source 选 GitHub Actions。Actions → Talent RSS → Run workflow。成功后在 Pages 显示的站点根地址后分别追加 major.xml 和 all.xml。每天北京时间 8:17、14:17、20:17 计划刷新，可能延迟。每次读取各栏目首页近一年公告，不跟踪截止时间，不解析附件。检查 Actions 日志是否有来源失败，部分来源失败时可能只发布其余来源。国内访问与 App 兼容性需测试。
