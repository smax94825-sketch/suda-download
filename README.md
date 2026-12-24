# SUDA Download

通过苏州大学 WebVPN 检索中国知网、下载单篇授权 PDF 的 Codex 技能。非苏州大学或知网官方产品。

## 安装

需要 Windows 11、Google Chrome、Python 3.11+、Codex 和本人的苏大访问权限。

下载发行版中的 `suda-download-portable.zip`，将其中的 `suda-download` 文件夹放入 `%USERPROFILE%\.codex\skills\`。如果下载的是 GitHub 源码压缩包，请先将解压后的文件夹改名为 `suda-download`。使用自定义 CODEX_HOME 的用户请安装到相应的 skills 目录。

在技能目录打开 PowerShell，首次运行执行以下命令以安装独立环境。

```powershell
python -X utf8 scripts/setup.py
```

新开 Codex 会话，输入以下任一请求。

```text
$suda-download 检索英语阅读教学
$suda-download 下载《请替换为论文完整题名》的授权 PDF
```

## 登录和使用范围

首次登录、短信和拼图均由本人在专用 Chrome 窗口完成。保留窗口，等待任务继续。登录过期后需要重新认证。默认专用 Chrome 直连，必须使用系统代理时将 scripts/config.yaml 中的 direct 改为 false。

同一 Windows 用户共享一个浏览器配置。多人应使用不同 Windows 账户。请勿上传或分享本地认证目录、签名链接、验证码及受限全文。遵守学校和数据库使用协议，遇到访问限制时停止操作。

## 验证范围

已在 Windows 上验证独立环境安装、模拟页面检索、单篇 PDF 结构检查和归档。开发过程中已观察到苏大工作台会话复用和知网机构标识。真实知网全文下载尚未完成端到端验收。页面结构变动可能影响功能。

详见 [技能说明](SKILL.md) 和 [苏大 VPN 服务](https://its.suda.edu.cn/2268/list.htm)。
