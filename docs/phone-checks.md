# 红米：怎么区分开关、注册和实际通话

[返回首页](../README.md) · [热点设置](windows-hotspot.md) · [实测与排障](field-notes.md)

适用样本：国行 Redmi Note 8 Pro，Android 11 / MIUI 12.5.6。不同运营商、系统版本、机型甚至同机换卡，菜单和能力可能不同。**只想复核套餐，不用装任何工具。**

## 不用电脑时

1. **先确认用的是哪张卡。** 本次只插英国实体卡，SIM 2 为空。双卡设备若无法确认默认拨号卡和移动数据卡，就先不拨。飞行模式开启后，单独开 Wi-Fi，确认热点名称。
2. **找本卡入口。** 设置 → 双卡与移动网络 → 对应 SIM 卡 → 启用 WLAN 通话。独立的“Wi-Fi 通话”页面在本机曾空白，本卡详情才有实际开关。
3. **缺少入口时再查机型。** 本次手机本身支持，换新卡后菜单隐藏。按照[小米 MIUI 帮助页](https://www.mi.com/global/support/faq/details/KA-13189/)，在系统拨号键盘手动输入一次 `*#*#869434#*#*`，**不要按呼叫键**。输入末尾符号后回到 SIM 详情核对。它会改变设备设置；已有入口时跳过。若整串仍留在号码框，清空后退出；无变化就停，不重复输入，不套用到其他品牌。
4. **确认开关。** 打开对应 SIM 的 WLAN 通话，退出再进入确认。若出现紧急地址、服务条款、PIN 或费用提示，由机主本人按真实信息决定。不能确认就停。
5. **等实际连接。** 看该卡的运营商 Wi-Fi 通话标识，而不是 Wi-Fi 信号格。出现后再等几分钟观察是否掉线。此标识是线索，后台套餐状态才是业务证据。若没有可靠迹象，也无法进一步验证，不要盲拨。
6. **本次的单次重启对照。** 首轮注册被拒时，确认无通话、没有待保存任务、能解锁手机且 SIM PIN 可处理。保持飞行模式和原网络设置，正常重启一次，核对 Wi-Fi 已自动连回原热点。已有稳定连接，就不要再试。

## 可选：Windows 上用 ADB 只读复核

仅限自己的设备。[安装 Android Platform Tools](https://developer.android.com/tools/releases/platform-tools)，看[ADB 使用说明](https://developer.android.com/tools/adb)。在受信电脑上打开 PowerShell，切到工具目录。仅连接一部授权手机，手动允许 USB 调试；USB 网络共享保持关闭。以下命令不拨号、不读短信、不写设置。

### A. 先确认设备和飞行模式

```powershell
.\adb.exe -d get-state
.\adb.exe -d shell getprop ro.product.model
.\adb.exe -d shell getprop gsm.sim.state
.\adb.exe -d shell settings get global airplane_mode_on
```

本次依次为 `device`、目标机型、`LOADED,ABSENT`、`1`。看见 `unauthorized`、多台设备、插卡位置与预期不符或 PIN 待解锁：先处理，不继续。`-d` 只选 USB 设备。

### B. 为什么有 WLAN 通话开关还不够

```powershell
.\adb.exe -d shell dumpsys activity service com.android.phone/.TelephonyDebugService |
  Select-String -AllMatches -Pattern '^\s*mPhoneId\s*=\s*[01]\b|(?:isWfcEnabledByPlatform|isWfcEnabledByUser|mImsRegistered)\s*=\s*(?:true|false)|mImsMmTelRegistrationState\s*=\s*[012]|onImsMmTelConnected(?:\s+(?:imsTransportType=)?(?:WLAN|WWAN)\b)?|onImsMmTelDisconnected|(?:Voice|SMS): (?:true|false)' |
  ForEach-Object { ($_.Matches.Value -join ' ').Trim() }
```

这是针对这台 MIUI 的字段筛选，不是自动诊断程序。重点按顺序看：

- `isWfcEnabledByPlatform` / `isWfcEnabledByUser`：功能可用 / 用户已开启。它们都为真，也可能没连上。
- 本机 SIM 1 对应 `mPhoneId=0`。只看同一张卡、最近一轮，找 `onImsMmTelConnected` 与 `WLAN`、当前 `mImsRegistered=true` 和 `Voice: true`。系统转储同时含有历史断开事件，不能只搜到某一个词就判断成功。隔一两分钟重查。
- 若机型不输出传输类型、无法区分卡槽、系统拒绝权限或字段缺失，记“未知”。不要把另一张卡的能力拼过来，也不要为此提权。`SMS: true` 不能证明发件送达。SIP 响应是本次额外对照，不要求普通读者导出信令。

### C. 漫游测试时确认没有借用 Wi-Fi

先按首页第 4 步启用本卡漫游、关 Wi-Fi，再执行：

```powershell
.\adb.exe -d shell settings get global wifi_on
.\adb.exe -d shell getprop gsm.operator.numeric
.\adb.exe -d shell getprop gsm.operator.isroaming
.\adb.exe -d shell getprop gsm.network.type
.\adb.exe -d shell dumpsys telephony.registry |
  Select-String -Pattern '^\s*mDataConnectionState=-?\d+\s*$'
```

本机看到 Wi-Fi 为 `0`、首槽 `46011`、漫游 `true`、`LTE`、首槽数据连接状态 `2`。这只是辅助检查，不代替浏览器实际加载网页。若手机有其他网络、代理或 VPN，先查清真实路径，不能擅自停用单位安全设置。

测试结束后按需恢复数据漫游和 Wi-Fi；不再调试时，关闭 USB 调试并按需撤销电脑授权。**不要把完整 dumpsys、logcat、调试序列号或系统诊断包贴到 Issue。**
