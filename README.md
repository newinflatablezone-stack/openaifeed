# Inflatable-Zone OpenAI Ads Feed

将 Awesome Feeds 导出的 Google RSS XML 或 XML.GZ 转为美国市场、USD 的 OpenAI Ads CSV。保留源 Feed 选中的商品及其 ID、链接、图片、库存和价格。无效行、重复 ID 或空目录会停止运行，避免上传不完整的目录。

## 生成 CSV

在 GitHub 的 **Settings → Secrets and variables → Actions → Secrets** 添加 `SOURCE_FEED_URL`，填完整的 Awesome Feeds XML 链接。仓库是公开的，源链接只填入这个 Secret。然后去 **Actions → Refresh OpenAI Ads feed → Run workflow**。成功后可在本次运行下下载 `openai-ads-catalog`，解压得到 `catalog.csv`。定时任务每天新加坡时间 10:17 左右运行。

本地运行使用 Python 3，无第三方依赖。

```sh
python3 convert.py source.xml catalog.csv
```

## 接入 Ads Manager

工作流每天将最新 CSV 发布到 GitHub Pages。只发布商品 CSV。源 XML 地址仍保存在 Actions Secret 里。

在 Ads Manager 的 **Tools → Feeds → Import Products → Hosted URL** 填入：

https://newinflatablezone-stack.github.io/openaifeed/catalog.csv

保存后到 **Upload History** 查看首次导入和接受的商品数量。GitHub Actions 负责更新同一个地址，Ads Manager 按自身的抓取频率读取。转换或发布失败时，上一版成功发布的 CSV 继续可用。查看 Actions 运行记录定位失败原因。

[OpenAI Ads Hosted URL 指南](https://help.openai.com/en/articles/20001268-create-campaigns-from-product-feeds)
