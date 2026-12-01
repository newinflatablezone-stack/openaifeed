# Inflatable-Zone OpenAI Ads Feed

将 Awesome Feeds 导出的 Google RSS XML 或 XML.GZ 转为美国市场、USD 的 OpenAI Ads CSV。保留源 Feed 选中的商品及其 ID、链接、图片、库存和价格。无效行、重复 ID 或空目录会停止运行，避免上传不完整的目录。

## 生成 CSV

在 GitHub 的 **Settings → Secrets and variables → Actions → Secrets** 添加 `SOURCE_FEED_URL`，填完整的 Awesome Feeds XML 链接。仓库是公开的，源链接只填入这个 Secret。然后去 **Actions → Refresh OpenAI Ads feed → Run workflow**。成功后可在本次运行下下载 `openai-ads-catalog`，解压得到 `catalog.csv`。定时任务每天新加坡时间 10:17 左右运行。

本地运行使用 Python 3，无第三方依赖。

```sh
python3 convert.py source.xml catalog.csv
```

## 自动同步到 OpenAI Ads

在 Ads Manager 的 **Tools → Feeds** 配置 SFTP 和 SSH 公钥认证。GitHub 仓库的 Actions **Variables** 填入返回的 `OPENAI_SFTP_HOST`、`OPENAI_SFTP_USER` 和（端口非 22 时）`OPENAI_SFTP_PORT`。Actions **Secrets** 填入配对的 `OPENAI_SFTP_KEY` 私钥及从可信渠道确认的 `OPENAI_SFTP_KNOWN_HOSTS` 主机公钥记录。非默认端口的记录主机编写为 `[host]:port`。配置后手动运行一次工作流，并在 Ads Manager 的 **Upload History** 确认文件处理结果。

公开仓库中的 Actions 产物可能被有访问权限的 GitHub 用户下载。若商品目录需保密，先将仓库设为私有，再配置源链接并运行。

[OpenAI Ads Feed 指南](https://developers.openai.com/ads/product-feeds)
