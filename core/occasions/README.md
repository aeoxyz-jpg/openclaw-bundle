# occasions — 节日 / 纪念日 / 生日（无状态、无网络、无 key）

按**确定性日期规则**算节日，加用户配置的生日。纯本地。**承重墙：节日日期脚本算，不靠模型。**
被 morning-brief 引用，也可独立问（"下个节日是啥"）。无状态：只读不写。

## 用法
```
python3.11 scripts/occasions.py <today_iso> <days> [birthdays.json]
# 例：occasions.py 2026-06-20 7 ~/birthdays.json → 未来 7 天的节日/生日
```

## 节日
- 固定：元旦、情人节、美国独立日、万圣节、退伍军人节、圣诞节
- 浮动（按规则算）：马丁·路德·金日、母亲节、阵亡将士纪念日、父亲节、劳动节、哥伦布日、感恩节

locale 默认美国节日；改 `HOLIDAYS_FIXED` / `HOLIDAYS_FLOATING` 常量可换地区。

## 生日配置
`birthdays.json`（装机填，**私有数据**，放本地或 personal-overlay）：
```json
[{"date": "MM-DD", "name": "妈妈"}]
```
见 `cards/birthdays.example.json`。
