# Joybuy 运营工作台 Windows 本地版用户指南

## 1. 这是什么

Joybuy 运营工作台是一个在 Windows 电脑本地运行的网页工作台，用于：

- 维护基础底表、供应商报价、品牌主数据、直供规则、SOA & MSRP。
- 计算补货建议、推荐供应商和寻源风险。
- 检查价格与促销风险，包括上下架异常、价格异常、昨日到货、长库龄库存等。
- 按当前筛选结果导出 CSV 或 Excel。

它不是云端系统。每个同事双击自己电脑上的 `Joybuy Ops.exe` 后，系统会在本机启动服务，并自动打开浏览器访问：

```text
http://127.0.0.1:8765/
```

## 2. 下载和启动

1. 打开 GitHub 仓库。
2. 进入 **Releases**。
3. 下载最新的 `Joybuy-Ops-Windows.zip`。
4. 解压到本地文件夹。
5. 双击 `Joybuy Ops.exe`。
6. 浏览器自动打开后开始使用。

如果浏览器没有自动打开，可以手动访问：

```text
http://127.0.0.1:8765/
```

注意：不要只下载 GitHub 源码页面里的文件。源码列表里不会直接出现 `.exe`，真正可运行版本在 **Releases** 的 zip 包里。

## 3. 数据保存在哪里

所有业务数据都保存在使用者自己的 Windows 电脑：

```text
%LOCALAPPDATA%\JoybuyOps\data\joybuy_ops.db
```

运行日志保存在：

```text
%LOCALAPPDATA%\JoybuyOps\logs\joybuy_ops.log
```

GitHub 仓库不包含你的真实底表、报价、库存、SOA、品牌主数据或导出结果。

## 4. 数据维护入口

进入页面后，先打开 **Data / 数据维护**。

### 4.1 基础底表

用途：所有补货、价格、品牌专项计算的核心数据。

页面内置了底表数据源入口：

```text
https://joybuy-easybi.jd.com/preview/5810?system=bi-new&sheet-id=kQLbxr-Ic9
```

使用方式：

1. 点击 **Open Base Data Source / 打开底表数据源**。
2. 从 EasyBI 下载最新底表。
3. 回到工作台，选择文件并导入。

导入规则：

- 每次导入会整表替换上一版 base。
- 导入成功后，国家下拉会自动刷新。
- 系统会按 `site` 识别国家；如果缺少 `site`，会尝试用 `team_id` 前缀推断。

页面还内置 **Base Template / 底表模板**，用于查看系统兼容字段。

### 4.2 供应商报价

用途：根据 EAN 匹配供应商报价，给补货模块推荐最低且符合规则的供应商。

模板字段：

```text
EAN, SKU Name, Net Purchase Price, Supplier
```

导入规则：

- 系统只读取前四列。
- 字段标题可以变化，但列顺序必须保持。
- 同一 `EAN + Supplier` 会覆盖旧报价。
- 新文件里少掉的报价不会自动删除。
- 如需删除，可以用页面上的清空报价或按供应商删除报价。

### 4.3 Brand Master Data / 品牌主数据

用途：给 Brand Focus 提供品牌、系列、型号、NPI、Part Number 等维度。

模板字段：

```text
Brand, SKU-更新版, model, Marketing Flag, NPI, Part Number, UPC/EAN, Description
```

导入规则：

- 以 SKU 为主键。
- 如果文件包含 `Brand`，只替换本次文件涉及的品牌。
- 如果旧 Apple 模板没有 `Brand` 字段，系统默认品牌为 `Apple`。
- 页面提供“下载当前品牌主数据”和“下载品牌主数据模板”两个入口。

### 4.4 Direct-Supply Rules / 直供规则

用途：定义品牌是否直供、是否有指定供应商、是否有 SOA。

模板字段：

```text
品牌, 是否直供, 指定供应商, 是否有SOA
```

导入规则：

- 导入后整表替换全部旧规则。
- 页面提供“下载当前规则”和“下载直供规则模板”两个入口。

### 4.5 SOA & MSRP

用途：维护活动期间的 SOA 未税金额和 MSRP。

模板字段：

```text
SKU, EAN, 品牌, SOA开始时间, SOA结束时间, SOA金额, MSRP
```

导入规则：

- SKU 和 EAN 二选一即可，不要求两个都填。
- 本次导入文件涉及到的品牌，会删除该品牌之前全部 SOA，再写入新 SOA。
- 未涉及品牌的历史 SOA 不受影响。
- SOA 金额按未税口径保存。

## 5. 补货建议

使用前必须先选择：

- 国家
- ERP

然后点击 **Calculate / 开始计算**。

核心公式：

```text
推荐补货数量 = FCST - 在途 - 可用库存
```

FCST 使用 7 天、第 8-14 天、第 15-30 天有效日销加权，并用 30 天有效日均限制异常放大。

供应商推荐：

- SKU 匹配以 EAN 为准。
- `001` 和 `1` 会识别为相同 EAN。
- Base 中同一 SKU 的 UPC 和 Barcode 都参与匹配。
- Apple 使用 Apple Quote Margin 作为供应商报价毛利下限。
- 非 Apple 且直供，不校验供应商报价毛利。
- 非 Apple 且非直供，使用 Non-Direct Margin Floor。
- Top 1 必须满足毛利条件；不满足时提示需要寻源，并把不合格报价放在参考报价中。

## 6. Brand Focus

Brand Focus 用于按品牌主数据复核特殊品牌或系列。

常用筛选：

- 国家
- ERP
- 品牌
- 型号 / model
- 子系列 / Marketing Flag
- NPI
- 推荐供应商
- 是否只看需要补货

展示内容包括：

- FCST
- 当前价
- 库存
- 建议补货
- 可用周转
- 含在途周转
- FCST Mix
- 仓报价
- 推荐供应商
- 市场价趋势

## 7. Pricing & Promotion / 价格与促销

使用前必须先选择国家和 ERP。

默认隐藏无风险或无需处理的商品；搜索 SKU/EAN 时可以强制展示。

主要风险包括：

- 促销价等于 JD 价。
- 有货或在途但未上架。
- 无货且无在途但仍上架。
- 昨日刚刚到货。
- 当前价格竞争力存疑。
- 直供价格不符合 MSRP。
- SOA 即将到期或日期异常。
- 长库龄库存。

长库龄风险使用“真实库存/库龄底表”，在参数配置里可设置阈值。例如设置为 `60`，则系统汇总 `60-90` 及之后库龄桶的金额，金额大于 0 即提示风险。

## 8. 参数配置

Settings / 参数配置中可以维护：

- FCST 覆盖天数
- 7 天、8-14 天、15-30 天权重
- FCST 上下限倍数
- 非直供补货毛利底线
- Apple 报价毛利下限
- 价格竞争力周转上限
- 长库龄风险阈值天数
- 推广标签条件
- HERO SKU 排名阈值
- VAT 税率
- SOA 到期提醒天数
- 建议价尾数规则

参数保存后，对下一次计算和导出立即生效。

## 9. 常见问题

### 导入成功后国家下拉为空

先刷新页面。新版会在 base 导入成功后自动刷新国家下拉。

也可以打开：

```text
http://127.0.0.1:8765/api/query-options
```

正常应返回类似：

```json
{"sites":["DE","FR","NL","UK"]}
```

### Chrome 显示 ERR_EMPTY_RESPONSE

1. 在任务管理器结束旧的 `Joybuy Ops.exe`。
2. 重新下载最新 Release。
3. 解压后重新双击 `Joybuy Ops.exe`。
4. 如果仍失败，查看日志：

```text
%LOCALAPPDATA%\JoybuyOps\logs\joybuy_ops.log
```

### 搜不到某个 SKU 或 EAN

先确认它是否存在于已导入的 base、报价或品牌主数据中。系统不会从外部网络自动补充 SKU/EAN。

### 是否会共享数据

不会。每个同事的数据都在自己的电脑上。你导入的报价不会自动同步到其他同事电脑。
