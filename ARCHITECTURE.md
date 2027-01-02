# 代码导航

项目使用 Warband Module System。Python 2 在构建时生成操作码列表，游戏运行时读取根目录 TXT。Python 的导入顺序决定哪些定义可用，游戏内执行时机由触发器、菜单和脚本调用决定。

## 从哪里进入

- [module_scripts.py](source/module_scripts.py) 在启动流程调用 cc_init_politics，文件末尾注册各组脚本。调用名加 script_ 前缀，例如 script_cc_found 对应定义 cc_found。
- [module_simple_triggers.py](source/module_simple_triggers.py) 负责领主轮询、内战与复国、每日同步、密信、王室和测试露营。领主轮询有自己的最短间隔，不能当成每日更新。
- [module_game_menus.py](source/module_game_menus.py) 从 cc_field 导入 contract_menus，菜单由多层导入逐步扩展。[module_dialogs.py](source/module_dialogs.py) 提供面见君主的入口。申请时设置弹窗标记，野外会谈还需设置 $g_leave_encounter，等待 map_free 后打开特权菜单。[module_presentations.py](source/module_presentations.py) 注册 politics_report 和 merit_report。
- [module_strings.py](source/module_strings.py) 与菜单、对话中的原文共同提供文本。简繁中文分别在 [cns](languages/cns) 和 [cnt](languages/cnt)。核对 game_strings.csv、game_menus.csv 以及相关对话键、寄存器和中文按钮留白。

## 机制与调用关系

下表前十一个文件从上到下逐级导入上一层。多处模块在导入时给已有菜单列表追加选项。调整导入时要确认菜单仍然完整且没有重复注册。

| 模块 | 定位线索 |
| --- | --- |
| [cc_politics.py](source/cc_politics.py) | cc_review_lord 评估忠诚与敌意，cc_can_leave 和 cc_can_enter 检查去留，cc_record_transfer 记账，cc_sync_politics 每日补查。另有政治报告、cc_census 和 cc_window |
| [cc_merit.py](source/cc_merit.py) | 原生脚本和玩家战斗菜单调用 cc_victory。cc_choose_grantee 调 cc_score_grant 评分，cc_redeem 在实际获封时扣余额并处理一次性优先权 |
| [cc_founding.py](source/cc_founding.py) | cc_found 处理建政、参战与 cc_restore_titles。cc_finish_civil_war 处理内战结算及加冕。脚本 cc_court 与王室菜单 mnu_cc_court 是不同对象 |
| [cc_crisis.py](source/cc_crisis.py) | cc_loss 记录失守，cc_league 结合 cc_support、签署人、据点与兵力决定是否调用 cc_found |
| [cc_contract.py](source/cc_contract.py) | cc_compact、cc_still_valid、cc_wronged 维护契约身份、有效性及请封争议。定义测试菜单与共享状态 |
| [cc_letters.py](source/cc_letters.py) | cc_contact、cc_correspondence、cc_reply 处理密信、条件、提醒和告密 |
| [cc_oath.py](source/cc_oath.py) | cc_join_rising 参战，cc_crown、cc_decide 判定加冕与履约，cc_land_due 跟进领地，cc_relief 处理救济 |
| [cc_royal.py](source/cc_royal.py) | cc_petition 和 cc_player_offer 处理请求与邀约，cc_favour 评分，cc_count_grants 计数，cc_award_regular 发放。cc_noble_council 分配 NPC 特权，cc_subsidy 在原生周入账脚本 calculate_hero_weekly_net_income_and_add_to_wealth 内结算 |
| [cc_restoration.py](source/cc_restoration.py) | 亡国快照、按日扫描、拥立会议和只读预览入口 |
| [cc_return_land.py](source/cc_return_land.py) | 按所属国核算携地条件、正式建政和空村补偿 |
| [cc_field.py](source/cc_field.py) | 独立实战测试、出征和观测，向政治机制测试菜单添加入口 |
| [cc_test_camp.py](source/cc_test_camp.py) | 独立测试露营。cc_test_start 定目标，cc_test_tick 按小时检查进度，cc_test_show 等地图空闲显示报告 |

每日契约触发器依次调用 cc_review_oath → cc_correspondence → cc_royal_day → cc_noble_day。先核对旧约，再评估玩家，最后处理 NPC。调换顺序可能使 NPC 抢先占用玩家邀约名额。

**复国入口** 在 module_simple_triggers.py 搜索 script_cc_return_dispatch。现有复国路径调用 cc_found，原因值 5 对应 RESTORE。拥立路径从 cc_league 进入，原因值 4 对应 REBEL。两者共享建政过程，但资格、统计和玩家契约不同。修改其中一条路径时回归另一条。

## 4.5A 游戏内复国观测

[cc_restoration.py](source/cc_restoration.py) 复用 cc_royal 的菜单导入链。灭亡触发器在改变状态前调用 cc_fall，每日 cc_return_day 调用 cc_return_scan。复用开局已有的 slot_center_original_faction。六国各自保存记录，模拟独占 fac_neutral 的同号槽。阵营 410–420 记录国家、日期、末代君主、天数、人数、资源和界面按钮。1000、1200、1400、1600、1800、2000、2200 分别加领主 ID 存成员来源、意愿（负数表示不可联络）、可用资金、随军、据点分、故土标记及誓约限制。政治报告页 8、9 为总览和每页八人的详情。

## 4.5B 拥立会议

cc_return_scan 在刷新后调用 cc_return_council。cc_return_preference 以君主身份匹配禁返记录。阵营 421–432 依次为状态、当选者、两方票数、支持数、核心数、人数门槛、核心门槛、开会时亡国天数、已筹备天数、备选人、中断次数。2400、2600、2800、3000 加领主 ID 分别为原票、当前支持角色及两个候选得分。状态 0–6 依序为休整、暂停、人选失效、支持不足、核心不足、筹备、议定。报告页 9 用 $cc_votes 切换名册与投票。cc_mock_tick 只推进中立记录的演算年龄，每步 20 天，沿用当下真实人物属性。

## 4.5C 携地建政

每日 cc_return_day → cc_return_scan → cc_return_council → cc_land_plan。遍历结束后 cc_return_dispatch 从真实亡国中择一，cc_land_commit 重扫确认后处理继位，再调用 cc_found 和 cc_return_grants，最后记录历史并通知。$cc_last_return_day 防止同日重复。模拟只到计划。入口和选址见 source/cc_return_land.py。

阵营 433–439 为计划状态、目标国、据点分、故土持有者数、排序分、预计人数、新封村数。3200 加领主 ID 存参战身份（0 不参加，-1 无城堡城市，其余为携地所属国），3400 加 ID 区分城市与双堡。450–455 留存最近复国日期、君主、王廷、人数、目标国、新封村数。领主 1610 记录建政国，1611 为一次性授地加分，cc_redeem 消耗加分，转阵营清除两项。

## 4.5D 实战原型

source/cc_field.py 追加 cc_field 菜单和三段脚本。cc_field_pick 预选，cc_field_launch 复核并生成 pt_kingdom_hero_party，绑定领主与部队，向斯瓦迪亚宣战并下达 spai_besieging_center。calculate_troop_ai 只跳过试验队的常规改令。process_hero_ai、三小时围城和 begin_assault_on_center 仍由引擎执行。每日灭国检查旁路计数，不豁免清除。

module_simple_triggers.py 搜索 enemy_capital，原每日护送命令直接覆盖引擎行为，不同步战略槽位。试验队在此及 decide_faction_ai 两处元帅集结改令点排除。cc_field_tick 每小时记录 $cc_field_* 观测值，脱战时检查战略槽位和 get_party_ai_behavior 的护送命令，先清空目标槽再重发以绕过同令短路。三小时攻城判定记录最近战力比和概率，begin_assault_on_center 记录实际下令。state 0–6 依次为未开始、进行中、攻克、失联、目标易主、超时、阵营清除。终态冻结每小时记录，解除可见性和改令保护，无回滚。测试替身见 docs/check_politics.py 末尾。

**复测定位**。在 module_simple_triggers.py 查 `$cc_field_ratio`、`$cc_field_chance` 和 `:siege_begin_hours`。报告保留上次判定值，未进入判定时默认零。`$cc_field_near` 按小时累计该队是围城方且距离小于 3 的采样次数。module_scripts.py 的 process_hero_ai 设置围城起始时间，begin_assault_on_center 下达攻击命令。回归测试在 docs/check_politics.py 末尾搜索 engine_orders 和 escort_guard。

第四轮 cc_field_launch 参数依次为目标、模式（0 原生 240、1 主动 240、2 主动 600）。cc_field_tick 优先处理终态和纠偏，使用据点槽 64 的本轮起始小时。$cc_field_attempt 在调用 begin_assault_on_center 前写入出兵后小时，0 表示未尝试。$cc_field_assault 表示已下令或观测到强攻子状态。$cc_field_combat 只认目标，$cc_field_other 记录其他对手。报告 reg52、53 对应尝试时间和其他交战，reg54 每次打开重新比较据点槽 54 与原部队编号，仅表示编号匹配，不能证明部队仍存在。docs/check_politics.py 执行编译后的原生强攻脚本与菜单报告，模拟引擎指令，不模拟战斗结算。

state 2 的 cc_field_capture 报告每次打开实时读取 s5 当前阵营名、reg55 城堡本体人数、reg56/57 乱军控制村数与当前附属村总数（村庄槽 120）、reg58 乱军是否活跃、reg59 距首次观测攻克的小时数。不会改写归属或重启 tick。回归由测试替身改变归属，覆盖失而复得的原守方和次日存续。

## 4.5E 夺城交接

[source/cc_handover.py](source/cc_handover.py) 在 field_scripts 末尾注册。cc_field_launch 模式 3 末君、4 宣称者。cc_field_stage_ok 校验新档，cc_field_stage 仅供测试，直接改写地图和旧臣阵营，不能在自然复国中调用。$cc_field_enemy 供日检、小时观测和宣战共用。测试只使用斯瓦迪亚对维吉亚。阵营 456、457 锁定当选人与另一候选，3600 加领主编号保存承诺权重，避免每日会议重算覆盖。

cc_field_tick 观察目标转属临时乱军时调用 cc_field_restore，参数为原国、交战国、首堡、原队、当选者。reg0 成功标记，reg1 写入 $cc_field_wait，1 身份或阵营冲突、2 被俘、3 部队失联、4 战斗中、5 同日已有建政。先核验再写 $cc_last_return_day。转移现有部队与领地，复核并重建 ROLE 和 SIGNED_BY，清除承诺。与 4.5C 共用 cc_return_finish → cc_found、cc_return_grants、历史和通知。cc_found 对已归国且仍带原队的君主保留出场标记，避免二次转阵营。state 2 在新模式代表建政成功。报告 reg40–44 为加入人数、补封数、原军现员、俘虏、乱军停用标记。大地图战斗、外交和真实驻军需实机验证。

自动战斗 game_event_simulate_battle 在 lift_siege、移交城堡和原生选守军后调用 cc_field_hold_capture。原生选守军排除元帅，process_hero_ai 在仍有围城命令且据点围城槽为空时可再写围城方。仅当试验队是本战胜者、主帅绑定有效、目标和部队同属试验乱军且仍在围攻该目标时清强攻子状态，立即改为 spai_holding_center。此处不执行建政或强制结束战斗。报告 reg45–48 为亡国时在任旧臣数、预选数、复核通过数、夺城即时转驻守标志。原生战斗界面可能在回调返回前仍显示旧对阵。

## 4.5F 远征预算

[source/cc_budget.py](source/cc_budget.py) 在构建时从 module_party_templates 提取六国实际增援，生成 cc_budget_pack。cc_budget_unit 使用游戏等级、保证配马和雇佣兵范围计算价格和围城战力。cc_budget_target 复用 cc_return_position 和原生 party_calculate_regular_strength，逐一读取直接附队，不碰原生临时集合。cc_budget_compare 按整组计算。cc_budget 仅在打开预算时调用，无每日触发器或新槽位。

cc_politics.py 第 9 页沿用 $cc_votes，0/1 为名册和选票，2–4 为三档玩家出资，5–7 为对应的含外援方案。$cc_choose 进入预算或切换金额，$cc_next 在预算内切换外援，$cc_toggle 回名册。reg40–44 为出资人数、旧臣认捐、玩家、外援和总额，45–49 为目标、控制国、地理档、守方战力和资助国，50–53 与 54–57 为两组价格、人数、比值和缺口。58 为状态，59 为敌国数，60 留给界面，61 为可援上限，62 为开关。docs/check_politics.py 复核六国报价、附队、难度、目标、试算隔离、按钮和三语占位符。

## 4.5G 周账与预选

troop 1620 上次结余（首期为初始财富），1621 本期领主补员累计，1622–1626 最近收入、军饷、补员、两次余额差、结算日。原生领主周结尾调 cc_week_close，征兵实际扣款处累计。复国详情 $cc_votes=8，名册 → 选票 → 周账 → 名册，cc_pledge 供周账和预算共用。弃档试验 cc_field_stage 在原国 faction 458–463 计身份、守誓、阵营、持城、队伍、合格，cc_field_volunteer 用 reg2 返回首个排除项。

cc_muster_pack / fill 由相同 roster 生成。cc_muster_plan 输出 reg30–36 为门槛、雇佣百分比、人数、总价、缺款、预付军饷、实际战力比。4.5G 入口重建中立模拟斯瓦迪亚会议，选 4.5E 同一目标。fac_neutral 464–466 记试验玩家金额、外援开关、财富下限，467–471 记旧臣实付、玩家实付、外国实付、总价、预付。模式 5 确认时重新检查，cc_field_launch 填兵验数、改旗、绑定后调用 cc_muster_pay。cc_prorate 按累计认捐分摊，二进制逐位计算避免大数乘法。party 470–472 为主帅、截止小时、剩余抵扣额度（预付额乘 168）。原生小时野战军饷累计前调用 cc_prepaid。模式 5 在补强攻请求前复用 cc_defense 检查驻扎援军和难度，与出兵队非英雄围城战力比较。

原生三小时攻城触发在实际重置队伍前调 cc_allow_recall，reg0 为 1 才继续。只对模式 5 当前主帅、原队、原目标、近城且仍占优并空闲或正在对城作战的情况返回 0。fac_neutral 472–476 分别记录对城交战小时采样次数、最近交战相对小时、拦截和放行次数、begin_assault_on_center 最近下令相对小时。出兵清零。菜单 reg30–35 分开读取当前交战、当前命令及前四个统计。cc_field_attempt 为最近主动请求时点，模式 5 不再以历史标志禁止续攻。

## 复国模拟入口

从模组根目录用 Python 3 运行 [docs/round6.py](docs/round6.py)。读取编译后的 troops.txt 与 party_templates.txt，复用第三轮君主特质和第四轮性格评价。输入、输出及局限见 [实验说明](docs/round6.md)。该离线模型不接入游戏触发器。

## 持久数据速查

槽号按对象类型分开，下表只列定位锚点。分配新槽前核对常量、硬编码数字、按阵营或据点编号偏移后的范围。调用其他脚本前保存仍要使用的 reg 和字符串寄存器。

| 载体 | 槽号与用途 |
| --- | --- |
| troop | 1200 起君主特质，1206–1212 故国与任职，1220 起事件次数，1230 加阵营编号记流放君主编号加一，1270 起五条履历 |
| troop | 1300–1306 评估记录，1360–1366 战功与封地，1400 加据点编号记攻城贡献，1543 签署阵营 |
| trp_player 与领主 | 玩家 1551–1570 契约，内含共用的 1561–1563 特权类型、授予人、期限。玩家 1600 已停用，1601–1605 邀约、消息与弹窗，NPC 1606–1607 军饷与最近补贴 |
| faction | 乱军 316–325 筹备状态，常规王国 330 起失守记录，390–394 王室授予日期、评估、累计支付及授予数 |

## 开局性格

source/cc_politics.py 的 RULER_PROFILES 按人物 ID 定义特质偏移、方向、阈值和是否强制。ruler_profile_ops 在编译时展开到 cc_init_politics 的原抽签与写槽之间，沿用 troop 1200–1205、$cc_initialized 和突出项索引。docs/check_politics.py 的 ProfileRolls 控制编译指令的随机输入，检查各分支、原值保留和重复调用。历史离线模拟仍按当时的生成规则解读。

## 构建与验证

贵族名册和中文名检查使用 Python 3 运行 [docs/check_nobles.py](docs/check_nobles.py)。脚本读取发布版物品、兵种、据点表及简繁语言包，核对同名编号、称号、姓名、固定封地与 [CSV](docs/nobles.csv)。家系、年龄和声望公式按源码手工转写，规则变化时先复查 [调查说明](docs/nobles.md)，再用 `--write` 重建名册。

以仓库根目录为工作目录。保留完整 V1.445 本地副本。批处理固定调用 C:\Python27\python.exe，从 source\misc files 取编译依赖，输出到 source 的上级。以下 PowerShell 命令在临时目录隔离编译。

```powershell
$stage = Join-Path $env:TEMP ("cc-build-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $stage | Out-Null
Copy-Item -LiteralPath .\source -Destination $stage -Recurse
& "$stage\source\build_module.bat" --no-pause
if ($LASTEXITCODE -ne 0) { throw "Build failed" }
Get-ChildItem -LiteralPath $stage -Filter *.txt | ForEach-Object {
    $target = Join-Path $PWD $_.Name
    if (!(Test-Path -LiteralPath $target) -or
        (Get-FileHash $_.FullName).Hash -ne (Get-FileHash $target).Hash) { $_.Name }
}
```

检查编译输出与 Process_Log.txt。只回填能由本次改动解释的 TXT 及对应 source/misc files/ID_*.py，留意变量表、脚本与字符串编号联动。历史发布版与完整重编可能有无关差异。回填后在模组根目录用 Python 3 运行以下测试。

```powershell
py -3 docs/check_politics.py
py -3 docs/check_preferences.py
```

若无 py 启动器，直接使用本机 Python 3 解释器。[政治测试](docs/check_politics.py) 解释编译后的指令并模拟部分引擎行为，[偏好测试](docs/check_preferences.py) 覆盖拒封与冷却组合。两者均不验证渲染、实际存档写入或长期 AI 平衡。docs/round*.py 是独立模拟，调整模型不会改变游戏。运行 `python docs/round7.py` 需 NumPy，读取 MOD 根目录 troops.txt 与 party_templates.txt，核对 12 套报价后重建 docs/round7_*.csv。情景及指标见[第七轮](docs/round7.md)。

## 4.5H 自然远征

[cc_campaign.py](source/cc_campaign.py) 由 module_scripts 末尾注册。日触发依次 cc_return_day、cc_return_dispatch、cc_campaign_day。小时触发保留旧试验并单独检查每个状态 2、3 的王国。cc_campaign_launch 复查名单、报价及兵数，cc_muster_pay 第八参区分真实王国和 fac_neutral。账单 467–471 按国记录，队伍 470–472 抵扣军饷。只有弃档入口调用 cc_campaign_fixture。fac_neutral 500 解锁该测试的到期按钮和地图可见性。

- 原王国 faction 480 为状态（0 等待、1 筹资、2 出征、3 占城待交接、4 冷却、5 耗尽、6 建政）。481–489 依次为次数、重开会议日、玩家承诺、队伍、目标、守国、出兵小时、最近交战或下令小时、最早出兵日。490–494 保存主帅阵营、职业、生成标记、待转阵营与所在中心。495–499 为当选人、失败或交接原因、确认占城小时、建政小时、主动请求次数。456–457 锁定主帅与对手，3600 加领主编号保存候补名单。
- 乱军 faction 480 及远征 party 473 反向指向原国。原生每日清除、同国联盟、无地护送、元帅改令与宣称者任务入口检查远征状态。cc_allow_recall 扩展至在目标城下占优的正式军。战斗胜利后 cc_campaign_guard 转驻守。小时复查按实际领地优先建政，cc_field_restore 允许已无原队且无其他在役队伍的获释主帅。cc_campaign_fail 只在无城且脱战时清理，撤销临时阵营与会议，冷却结束重新积累 60 天。
- 复国详情复用 $cc_step，模拟页推进、真实名册页承诺，预算页试投独立。测试步骤见 [进度](PROGRESS.md#45h-自然远征)。

## 4.5I 建政专项

cc_h_test 的 cc_h_weak 进入 cc_campaign_weak_fixture。复用 4.5H 初始化成功才设置 fac_neutral 501。cc_campaign_launch 在支付并发令后检查 500、501、斯瓦迪亚及首次出兵，消费标记，再复查目标归属和交战。调用 party_remove_members_with_ratio 100 逆序移除非英雄驻军，加 12 名斯瓦迪亚民兵。未改驻扎领主、俘虏或建政脚本。状态 4 用原王国 496 映射 cc_h_cause1 至 4。

逃兵处理见 module_simple_triggers.py 的 reduce the size of deserters 和 lords recruit deserter parties。两者筛选 deserter_party_template_begin 至 end（不含）。每周人数超过理想值一半时按栈移除约一半非英雄。cc_campaign_fail 留用 pt_kingdom_hero_party，改阵营为 fac_deserters、清除领主队类型并设半径 5 巡逻，不在上述模板范围。

## 4.5J 据点历史与复国记录隔离

cc_window 在开局和每日以天数模 180 取样。常规王国的据点数、累计损失、城市数分别存放在 600–779、780–959、1000–1179。乱军阵营的起事历史另存于对应乱军，领主名册从 1000 加实际领主编号起算。旧据点数 400–579 会侵入 410–499，反过来 cc_fall 的清零也会污染领土变化。维护时同时核对动态索引和固定槽。回归让窗口连续跨越多个周期，检查全部六国的空记录、建政记录和三组历史。

## 4.5K 保存路径

module_simple_triggers 的每日分支在测试目标为零且开启每日存档时调用 cc_auto_save。测试中由 cc_test_tick 选择节点或常规保存。cc_test_camp.py 的 save_scripts 追加在 campaign_scripts 后，保留旧脚本编号。fac_neutral 槽 502 记录请求日加一，初值零。里程碑先结束露营，再请求保存，返回后置 cc_test_report，由 map_free 触发 cc_test_show。操作码 985 无写盘成功回执。docs/watch_save.ps1 独立运行，每半秒检查一次存档元数据，变化时或每十秒记录进程内存，退出时提取日志阶段。可用 -SnapshotLog 参数单独分析已有日志。

## 4.5L 城市进出专项

[cc_town_test.py](source/cc_town_test.py) 由 module_game_menus 接入 town_menu_cheats 和 town。fac_neutral 的 503 存目标城市（0 停止），504 存回到地图的轮数，505 为阶段（1–12 等待地图检查，-1 等待城市回调，13 等待返回确认，0 停止）。零间隔触发器经 map_free 调 cc_visit_tick，再由 start_encounter 走 game_event_party_encounter、castle_outside、town。城市菜单末尾共用 town_leave_ops。重定向优先，失去回调后回到地图即停止。脚本及菜单追加，未增加全局变量。

## 5.1 一城之主

[cc_first_city.py](source/cc_first_city.py) 经 cc_royal 的 cc_court 进入。新菜单和脚本追加，qst_cc_first_city 放在 quests_end 前。使用原生任务日志，立约时登记，完成或离开阵营时移除。建议新档。

玩家 troop 槽 1640–1649 依次保存任职国、起始日、承诺国（0 未立约，-1 已兑现）、目标、集结地、号召阶段（0 可用、1 集结、2 随行、3 用尽）、到期小时、响应人数、获封城市和翻页偏移。1660–1665 是当页候选。每位响应者 1650–1653 存原部队、任务行为、对象和原军令时间。每小时核对效忠、战争和军令，检查身份、对象和时间后才解除任务命令。原生 NPC 决策保留元帅分支在前。部队变更命令后不强拉回来。玩家槽 1654–1656 存首轮人数、待命人数和下次复判小时。cc_fc_poll 每 24 小时只评估未参与者，先判定再清理被覆盖的命令。集结沿用巡逻战略槽，发令后将 slot_party_ai_substate 置 1 跳过原生近城巡逻切换，距离 3 内脱战设 ai_bhvr_hold。出征或解散由原生命令接管。

地图战斗和玩家主攻、助战菜单在攻城移交后调用 cc_fc_capture。只处理承诺国新夺、尚未分配的城市。调用原生 give_center_to_lord，复核玩家归属后完成任务。cc_merit 的 award_service 共享战功扣减与攻城记录清理，首城不消费其他优先权。自攻跳过二次请封。测试见 [5.1](docs/phase51-test.md)。

## 5.2 换地

source/cc_land.py 由菜单和脚本末尾引入。玩家槽 1670–1676 依次为双方据点、偏移、对方、差额、可收额、方式，1677–1681 为五行候选。中心槽 485 为解锁日。cc_land_settle 重算报价核对后直接交换产权、旗帜和笔记，避开常规授封。cc_land_commit 是复国脚本，不能复用。trp_temp_troop 的 1800 起槽临时快照两方驻军、伤兵与俘虏。按栈重建不保证保留兵种升级经验。箱子逐格交换并核对容量。

## 5.2 导航

source/cc_ui.py 在菜单注册完成后重排原选项并追加子菜单，保留原有条件和执行逻辑。玩家槽 1682 记录指南入口，0 报告、1 营地。政治报告在 cc_politics.py 的 load_report 中按页号着色，详情页继承父栏目。调试入口仅在开启作弊并按住左 Shift 进入相应父菜单时显示。涉及新档跳过、政治实验室与千天露营、进出城测试、首城跳门槛、报告调试项。原有实机清单的入口说明以此为准。

## 5.2 记录筛选

cc_notes.py 的 cc_notes_scan 以 0 统计、1 应用、2 恢复。用 troop_set_note_available 和 party_set_note_available 暂时改变原生列表，change_screen_notes 打开首条。玩家槽 1683–1686 保存类别、阵营、级别和已应用类别。进入报告、返回筛选或地图空闲时恢复。槽 1687 在招募时记录人物解锁。旧档以同伴职业和队伍历史补判。排除原生隐藏的 trp_knight_1_1_wife。

## 5.3A 代建

cc_aid.py 复用 center_manage 和 center_improve，确认时重算价格。原建筑槽 129–133 不变。中心槽 486–490 各存（原领主 ID 加一）乘 10 加奖励，491–495 保存对应完工编码。原完工触发器调用 cc_aid_finish，核对编码并清除凭据。

## 5.3B 捐助与恢复

cc_aid.py 的 TIERS 生成菜单和支付参数。cc_aid_donate 复核当前村庄、档位、余额和村庄槽 496 的下次可捐小时。process_village_raids 每两小时调用 cc_aid_recover 推进 1 格。捐助仅对已洗劫村庄追加天数乘 12 格。进度 10、51、101 依次换烟、清烟改荒村图标、恢复村庄并清零。

## 5.3C 领主建设

cc_works.py 在周结后运行 cc_work_choose，在收税前运行 cc_work_relief。中心槽 497 为出资人 ID 乘 1000 加项目槽，498 为自动换村保护截止日，499 为遇劫风险截止日。领主槽 1690–1693 分别记录在建地点、本期支出、上期支出和下次可救灾日。cc_work_finish 只释放匹配工程，cc_week_close 结转明细。预算取实际周薪与招募支出。熔炉加成写入 get_center_ideal_prosperity。

## 5.3D 领地建设报告

cc_orders.py 在导航整理后插入报告入口。玩家槽 1700–1707 记录阵营、页偏移、据点、领主、项目、报价、等级、在建过滤，1708–1712 为五行据点。cc_order_list 只填本页，cc_order_check 复用 cc_work_price 和 cc_work_budget，cc_order_sign 核对原价和等级后调用 cc_work_start，消费报价。完工走与自主建设相同的触发器。

## 5.4A/B 正规驻军

[source/cc_guard.py](source/cc_guard.py) 在 install_orders 后向 village 插入入口。村庄槽 600–609 依次为总人数、栈数、下次补员小时（0 关闭）、目标、预算、偏好、招募游标、上批人数及花费、外出部队编号。610–709 为紧密名册，每栈存兵种 ID × 128 加人数，删除时用末栈填空。[双栏调兵](source/cc_guard_view.py) 使用玩家槽 1720–1722 保存随行部队（右）、驻军（左）分页偏移和批量。trp_temp_array_c 的 0–18 存按钮，25–36 存对应栈序号，40 起映射健康主队栈。每次调动后重建，画像采用 tableau_game_party_window。村庄主菜单仅在简繁翻译尾部增加 56 个半角空格和一个全角空格，税务选项单独使用 village_collect_taxes_qst，避免移动城镇菜单。调兵按引擎返回的实际数量记账。cc_land_settle 和原生换村调用 cc_guard_swap。

原逐小时工资触发器先运行 cc_guard_tick，按需招募，再按上级城堡或城市调用 npc_get_troop_wage 并折算庄园比例，直接累加领主槽 443，勿在周报重复扣费。庄园与学校读槽个位数。activate_player_faction 在玩家分支复用 str_default_kingdom_name，保留原命名标记。mod_options 加载时重置输入框句柄和玩家槽 1723，仅在玩家为在位君主、输入框有效且本次确有非空编辑时写回，不再设置首次命名标记。回归入口见 docs/check_politics.py 末尾。

## 5.4C 驻军出村

[source/cc_defense.py](source/cc_defense.py) 在领主和玩家写入洗劫者后调用 cc_def_start。609 存地图队 ID，710 为迎战、撤离、暂驻、返程（1–4），711–715 依次存目标据点、出村领主、原阵营、洗劫者 ID 加一、繁荣损失。pt_cc_guard 的 716 反查村庄。cc_guard_tick 在补员前核验模板和反向引用，战斗期间跳过回收。按原栈倒序扣减，保留名册作计薪依据。cc_def_join 仅参与本村本轮交战。process_village_raids 读 slot_town_prosperity 后调用 cc_def_loss，玩家战利品菜单正文与继续按钮分别读取 715。新一轮洗劫重置 714、715。

## 5.4D NPC 驻防

周薪触发器先运行 [cc_patrol_plan](source/cc_patrol.py)，按村写入风险档 719。洗劫结算先检查原 499 截止日，连续遇劫才更新 717 的高风险截止日。各领主关账、选择工程后，cc_patrol_week 按 2、1、0 扫村。cc_patrol_funds 复用 cc_works.budget_ops(False)，仅免去在建工程限制。招募成功后设村槽 718 为下次允许购买日，扣领主财富、记入 1621，次周转入 1624。军饷仍由 cc_guard_tick 按小时累加。

玩家和 NPC 共用 cc_guard_batch，调用者负责资格、时钟、付款，返回 reg0 人数和 reg1 费用。NPC 采用均衡偏好，不写玩家开关及上批支出。村庄正文使用 s57 与 reg59 显示人数，名册和调兵权限仍独立。回归见 docs/check_politics.py 的 5.4D 段。

## 村庄地图提示

game_event_detect_party 和 game_event_undetect_party 只对村庄写入侦察标记 720。cc_guard_hint 读取 600、601、609 和 610 起的兵种栈，用 s58、s59 和临时保存还原的 reg60 组合 party_set_extra_text。保留 pf_hide_defenders，避免混入农民。名册增减、换村、出村和回收时按标记刷新。村庄状态变更及阵营变化取消洗劫时同步刷新。脱离侦察后只保留原生状态。回归模拟引擎事件，未模拟实际视距和渲染。

## 5.4E-1 学校

[source/cc_school.py](source/cc_school.py) 在周结工程之后、NPC 招募之前按村调用 cc_guard_train。721 为玩家授权开关，722、723 为上次周结训练人数与费用，724 为结算日加一。读取文化一阶兵根节点的两条升级分支，先处理二阶再处理一阶。费用走 game_get_upgrade_cost，NPC 写入 1621，军饷继续按小时结算。cc_school_score 返回工程基础分，cc_work_choose 继续处理首次建设、性格、预算和跨辖区折扣。


## 5.4E-4 村庄报告

[source/cc_villages.py](source/cc_villages.py) 由 cc_politics 的页签 10–13 调用。打开页面时按现属阵营扫描村庄，详情仅计算当前页。阵营槽 1199 暂存可点击行，每次绘制汇总时重置。cc_vg_units 读取 719、722 与驻军名册，沿用 cc_patrol_funds、cc_patrol_target、cc_guard_cap 和 cc_guard_wage。cc_vg_works 读取 129–133 及 499 减 60。

cc_defense 使用村庄槽 730–736 分别累计迎战、守住、失守、撤离、掩护生效、撤离途中覆灭、击退强盗。737 标记待决迎战 1 或撤离 2，结算或清理后归零。cc_def_loss 消费一次性掩护标记，cc_def_tick 检查幸存和返村。验收时比较连续开关报告、读档、同次洗劫结算前后的计数。


## 5.4E-2 失村整编

[source/cc_reorg.py](source/cc_reorg.py) 与 cc_guard_tick、cc_def_tick 配合。村槽 738 保存名册原主编号加一，随协议交换移动。held 拦截尚未整编的异主名册。留村部分按小时先核对，外出部分等脱战扣除伤亡再处理。领主槽 1750 是待归队兵种数，1751 起按兵种与人数成对存放。cc_def_release 在原生计薪前核对领队及俘虏状态，未交付时计入 443。村庄战绩不随队移动。


## 5.4E-3 自主换村

exchange_villages_between_lords 在 game_start 传 0，每日触发器传 1。仅后者成交写入两村槽 739（到期日）和 740（成交阵营）。[cc_works.py](source/cc_works.py) 中 cc_work_candidate 检查两村，cc_work_swap 核对工程和驻军，cc_guard_swap 再交换名册。cc_work_unlock 在原生改属、叛乱及复国交接后核对阵营，每日检查前再复核。5.2 的 cc_land_check 只读原有换地锁 485。

## 5.4E-5 NPC 洗劫

[source/cc_raids.py](source/cc_raids.py) 由 module_scripts 末尾引入。cc_raid_force 每轮选村只扫描一次领主，cc_raid_rate 复用 cc_def_power。npc_decision_checklist_party_ai 的四条自主选村分支与 find_center_to_attack_alt 的元帅村庄评分都读取意愿。命令及抵达用 cc_raid_review。process_hero_ai 子状态 0 调 cc_raid_pick，子状态 1 在 village_set_state 前复核。cc_raid_abort 通过原生状态切换解除任务，进攻队槽 741、742 记录最后放弃的村庄及截止小时。已由本队发起的洗劫不重复判定。

### NPC 洗劫统计

村庄槽 743–749 依次为劝退、开抢、得手、中断、有防开抢、有防得手和本次状态（0 空闲、1 无防、2 有防）。cc_raids.py 的 rate 用 reg1 标识驻军否决，只有 process_hero_ai 执行 abort 时计劝退。登记进攻方后、cc_def_start 前调用 cc_raid_begin。village_set_state 和转阵营直接中止路径调用 cc_raid_finish，消费本次状态防止重复结算。cc_villages.py 第 14 页调用 cc_raid_ledger，reg41–49 返回村数、劝退、开抢、有防、得手、中断、进行中和两组得手率，空样本返回 -1。

### 5.5A 普通兵种验证

module_troops.py 末尾追加 trp_cc_probe（1146，等级 22，非英雄），保留旧编号与发布版旧兵种数据。cc_probe.py 在 camp_cheat 下通过作弊和左 Shift 双条件开放。只对测试兵写单复数名、分组、属性、技能、单手熟练度和物品。按实时差值执行增减。A2 将配置编号改存玩家 troop 槽 1657（0 未设置，1 步，2 骑）。先从 0 开始逐格置 -1，再添加整套装备。module_simple_triggers.py 追加返回地图重建和每小时复核两个触发器，仅作弊开启且有有效编号时运行。按小时只在力量、装备集合或件数异常时重建，不能单独识别名称丢失。菜单只读取实际数值、装备集合、件数与战马数。验收见 PROGRESS.md 开头。

固定旗标 tf_guarantee_horse 影响 game_get_troop_wage，tf_mounted 与分组也属不同概念。正式版需核对世界地图速度、军饷、regular_troops_end 范围外的战损统计和普通兵种读档。docs/check_politics.py 模拟带符号增减与读回，不模拟引擎对负值的限制或存档序列化。

### 5.5B 共享名册

[source/cc_private.py](source/cc_private.py) 在 town 的 walled_center_manage 后添加私兵管理入口（5.5C2 起），读取 $current_town 并在保存前复核城堡或城市归玩家。玩家 troop 槽 1900–1935 每三槽保存一项（兵种、护甲、训练，兵种 0 表示空），1940–1944 为页码、索引和三个草案值。页面与索引从 0 开始，选项从 1 开始。取消不改正式槽。

trp_cc_private_01 至 12（1147–1158）追加在试验兵后，无升级边。cc_private_apply 从正式槽重建设计，使用 reg40、s40 生成名称。返回地图重建所有已编制项，每小时仅补救力量低于 15 的模板重置，无法单独识别局部装备丢失。失地不清空记录。模板暂用 22 级和固定装备保证标记，接入招募前须处理步骑军饷及装备成本。测试见 docs/check_politics.py 的 5.5B 段。

### 5.5C 军械库

[source/cc_armory.py](source/cc_armory.py) 在编译脚本时读取 module_items 和 module_troops。六国从各自初阶兵至信使前，固定前缀元组取物品编号。两个 zendar_chest 的初始清单中排除三件黑装，其余特殊物品优先级最高。进入主页时 cc_arm_init 首次写入物品槽 90 来源和 91 类别。来源 1–63 是六国位掩码，64 特殊，128 通用，129 暗黑。物品槽 92 为已研究标记。cc_arm_status 输入物品编号，reg0 返回 0 不收录、1 已开放、2 需研究、3 已研究，reg1 为来源。

cc_fc_service 在宣誓、婚姻和每小时检查时调用 cc_arm_service。玩家 troop 槽 1950 存文化位掩码，1951 存自立所选位，1952–1959 为类别、起始偏移、总数、选中物品、背包格、前缀、报价和筛选。1960–1974 为五行物品、格号和前缀。背包从 10 起算，界面从 1 编号。cc_arm_research 重新检查领主、格号、物品、前缀、文化、报价和资金后才扣款或清空对应格。docs/check_politics.py 以发布版 troop 清单交叉检查分类，并模拟菜单及结算。引擎实际存档、前缀显示和扣款仍需实测。

### 5.5F 据点自动招募

[source/cc_hire.py](source/cc_hire.py) 的 prsnt_cc_hire 使用 trp_temp_array_c 槽 5–7、10–33 存控件，100–111 存草案。城镇与城堡槽 800–811 保存数量，812 合计，813–814 上周支出和已用点，815–826 各项实招，827 上周计划合计。转封、失守及换地调用 cc_hire_clear，每小时及周结另检查归属。玩家槽 2400 保存已结算的 g_next_pay_time。

budget_report 在旧债后传入现金加净变化。cc_hire_week 返回 reg10–12 费用、实招、计划，费用只从净变化减一次。手动查看改调 cc_hire_preview，两者共用 orders、account。预估以 trp_temp_array_c 的 2300 加据点编号为临时已用点数槽，前后清零，不执行入驻、清理计划或写结算标记。cc_hire_info 复用 cc_cost.rates 和 saved_gear，reg13–16 为模板、等级、点数、单价。两处工资脚本对私兵用 cc_hire_mount 判正式坐骑，沿用原生驻军和统御处理。保存设计先重报换装价并校验，现金足够才扣款和提交。回归见 docs/check_politics.py 末段。

### 5.5E 私兵费用试算

[source/cc_cost.py](source/cc_cost.py) 追加 cc_cost_roster、cc_cost_quote 和 mnu_cc_cost_detail。设计页和明细共用报价。cc_cost_roster 复用 cc_private.unit 解析正式模板，用 party_count_members_of_type 汇总主队及领主为玩家的城市、城堡。切档与保存时重新核对人数，不依赖先前报价。保存时仅允许现役兵种保持原等级。

reg19 为正式档位（旧模板为 2，空名额为 0），reg40–41 为全套基础价与装备费，reg44–49 为训练费、训练点、招募费、野战周薪、驻军周薪、统御，reg50–54 为随军、驻军、合计、城数、堡数，reg55–58 为新增基础价、单人换装、总换装、预计现役周薪，reg59–63 为本地训练点、本地人数与费用、全部人数与费用。旧装备从正式九槽或旧预设读入临时变量，逐件匹配后仅清除局部副本。报价不写槽或资金，不接入周结。docs/check_politics.py 的 5.5E 段使用发布版物品价格。

### 5.5D3 原生悬停要求

module_scripts.game_get_item_extra_text 仅在 prsnt_cc_arm_gallery、prsnt_cc_kit 活动时为装备预留第 0 条附加信息，原有条目顺延一位。cc_gallery.need 编译为 cc_arm_requirement，按 item_get_type 和 item_get_difficulty 写入 s58、reg38，底栏复用相同文字。背包样品按量产基础要求。docs/check_politics.py 对照 item_kinds1.txt 验证两页的附加行及非活动状态，不模拟引擎排版。

### 5.5D2 训练与装备要求

cc_private.unit 按正式档位选择原生等级模板，15 / 22 / 29 / 36 级首编号分别为 1172 / 1147 / 1184 / 1196，各连续 12 项。未存新配点的旧设计保持原 22 级模板，重新保存后启用分档。未来招募与换档须处理旧模板的现役兵。原预设只用于兼容和初始化。

玩家槽 2150–2164 为九技能和六熟练度草案，2165 为武器分类。2200–2391 每项 16 槽为十五个正式值及启用标志。cc_arm_kit_budget 返回 reg30–36 为等级、两项余额、两系技能上限、熟练度上限和超限标志。prsnt_cc_train 只改草案，保存前重新核验。cc_private.REQ 共用于图鉴提示和装备校验，图鉴临时槽 18、19 用于切换提示，选装页 30–39 为分类按钮。

### 5.5D 私兵选装和命名

[source/cc_kit.py](source/cc_kit.py) 复用图鉴的 grid、hover 和临时行布局。进入选装时初始化物品槽 93–95（类型、难度、骑乘禁用），以板甲类型 13 判断初始化版本，保留研究槽 92。cc_arm_kit_rows 与 cc_arm_kit_check 共用部位判断。保存前复核，reg42 为错误码，reg43 为分组。cc_arm_kit_commit 写入正式记录后调用 cc_private_apply。

玩家槽 1980–1988 依次为四武器、头、身、手、脚、马，1989–1991 为自选标志、改名标志、编辑部位。2000–2143 每项 12 槽为九件装备、两标志及分组。旧记录无自选标志时沿用预设。trp_cc_label_01 至 13（1159–1171）为非活动英雄，前十二个存正式名字，末个存草案。四档模板重建需复验。测试见 docs/check_politics.py 的 5.5D 段。

### 5.5C3 军械图鉴

[source/cc_gallery.py](source/cc_gallery.py) 追加 prsnt_cc_arm_gallery，沿用 all_items 的八列容器、图格尺寸、物品模型和原生悬停提示。九个固定分类按钮使用槽 20–28，与大图分区。cc_armory.scan 的筛选值 2 接受状态 1、3。旧文字菜单保留编号，无入口。cc_arm_gallery_rows 在 trp_temp_array_c 的 40 起每行暂存物品、实际背包格、前缀、按钮和图标句柄。槽 0–17 用于数量、悬停行、选中行、待确认方案和控件句柄。按行匹配事件，移出旧行不关闭新行的提示。

cc_arm_gallery_pick 只写选择和报价。切换物品或重开界面清除确认状态。确认后调用原 cc_arm_research 重新校验和扣除，不复制物品图鉴的作弊操作。docs/check_politics.py 末尾模拟编译后的加载、悬停和点击事件，不能验证渲染。

## 战后缴获过滤

source/module_scripts.py 的 party_calculate_loot 先将含 give_special_loot 奖励的 trp_temp_troop 逐格复制到首个库存。最后一次 troop_loot_troop 之后、清空原件和按价值排序之前，扫描 temp_array_a 至 j 的背包格。首库存与原件同格同物的条目保留，其余按两份 zendar_chest_backup 初始备份过滤，不依赖动态奖池、获奖标记或军械图鉴。docs/check_politics.py 的 loot_filter 执行编译片段，模拟引擎已生成缴获后的库存。
### 贵族私兵图鉴（5.6A）

module_troops 末尾 trp_cc_hedge 至 trp_cc_gate_blade 共 27 个模板。cc_retinues.companies 定义 22 支的国家、人物、编制、变体与混编比例，供图鉴、混编试领和组军共用。module_items 在 items_end 前加非商店双手枪。cc_ui_atlas → cc_ret_index → 国家 → 故事 → prsnt_troop_note，限定私兵翻页范围。Python 3 运行 [私兵检查](docs/check_retinues.py) 核对发布表、详情链接和双语键，不验证引擎选装。
### 贵族私兵首次组军（5.6B）

[source/cc_retinue_start.py](source/cc_retinue_start.py) 在 game_start 分封后、城堡城镇建军前调用 cc_ret_init。人物槽 2410–2420 依次为两种模板、第一组比例分子与分母、最低与最高编制、身份类别、本人或父亲、儿子、首发计划与已发标记。计划按支抽一次百分数，乘总编制四舍五入，父子按份额拆分。普通领主无开局部队时等首次组军。宣称者无计划。

create_kingdom_hero_party 在原生首次招兵循环之前调用 cc_ret_issue。核对领队和部队，消耗一次资格，再按理想人数剩余空间裁剪。原生 spawned_before 被重置也不重发。cc_ret_cap 输出 reg0 个人、reg1 总编制、reg2 首位份额。图鉴 cc_ret_status 输出 reg40 上限、reg41 现役，父子页先把父亲数据保存到 reg42、43 再取儿子。无周期触发器。docs/check_politics.py 用模拟的理想规模 100 检查编译指令，真实组军和战场表现仍需新档确认。
### 贵族私兵周结（5.6C）

game_start 在 cc_ret_init 前单次调用 cc_ret_classes。cc_ret_status 用 party_count_companions_of_type 统计非俘虏成员。原生 168 小时结算更新 g_next_pay_time，calculate_hero_weekly_net_income_and_add_to_wealth 写回净财富后、cc_week_close 前调用 [cc_ret_week](source/cc_retinue_week.py)。用 1621 合并实付招募费，原周账写 1624，工资仍由原小时累计。

领主人物槽 2421–2430 依次为周结标记、整支抽量日期（首位成员）、个人基础补量、四分之一人余数、本周与上周未用整额、地点系数 0–4、实招、实付、转驻。图鉴 reg44–46 为最近周结百分比、人数、费用，父亲另存 reg47–49。cc_ret_rate 检查本人、领队、附着据点和直属领地。cc_ret_quota 在父亲处防止重复抽量。cc_ret_room 兼查家族总数。cc_ret_scan 找健康低级兵并统计工资，cc_ret_garrisons 核算驻军和可接收据点。cc_ret_buy 按原生价格和预计工资逐人核算，cc_ret_deliver 检查增删结果，失败撤回暂加成员并停止本周尝试。check_politics.py 模拟队伍操作、统御 5 和理想规模 100，执行编译后的价格、工资与补员指令。
### 骑射与家族转阵营（5.6D）

cc_retinue_start.defaults 编译时扫描 farmer 至 town_walker_1 前的单人装备池及贵族私兵模板，开局指定第 5 组（内部 4）。cc_private 的选装校验单独按实际装备写组别，骑射和骑兵均走骑乘处理。

领主槽 2431 为个人冻结上限，0 表示共享。change_troop_faction 在解除元帅前调用 cc_ret_align，cc_record_transfer 覆盖其他有记录的路径。重复调用不重新冻结。未记录的直接变更由政治同步或 cc_ret_week 在结算前按实际阵营补查，此时只能按发现时的编制冻结。cc_ret_cap 保持三个返回值的含义，cc_ret_room 冻结时跳过对方兵数。图鉴只读，父子页 s50 显示状态。原生超员裁军两轮扫描均跳过槽 2410、2411 对应模板。
### 宣称者起兵（5.6E）

[cc_retinue_claim.py](source/cc_retinue_claim.py) 复用人物槽 2419 PLAN、2420 ISSUED。cc_found 按实际加入人数调用 cc_ret_reserve。create_kingdom_hero_party 先执行 cc_ret_join，再走排除宣称者的 cc_ret_issue 和原生招兵循环。玩家路径在 module_dialogs 的 lord_give_conclude_2 加入主队后直接调用 cc_ret_join。按部队人数增量扣 game_get_join_cost，记入 1621。已发放者依原资格参加周结，转阵营与政权交接不改标志。

cc_ret_muster 包装 cc_muster_plan，读取阵营 422 推举人、425 支持数。政治报告建议行、动员缺口与 cc_campaign_launch 共用试算。reg29 是 reg32 中的私兵数，reg33、35、36 分别含总价、两周预付和攻守比。常规组数为（总人数减私兵）除以 20。cc_ret_fill 负责混编，临时部队及领队人数核验后才走 cc_muster_pay 和首批确认。一次性实验菜单仍沿用原常规组试算。docs/check_politics.py 覆盖六名宣称者和强制指定候选人的远征失败重试。
### 5.6F 贵族私兵移交

- `source/cc_retinue_transfer.py` 在编译时为战后自动收俘、自动解救、扎营两种接收选项和 AI 劝降生成分支。限贵族私兵连续模板范围（以 trp_cc_hedge、trp_cc_gate_blade 为界）。先按来源实减添加，再按目标实增退回差额。reg0 返回实到数。解救来源为临时队伍的健康兵栈，不用于搬运野战伤兵。劝降允许同队跨名册，主队再查空位，士气与逃跑记录用实到数。
- 战后分配前无条件清空 p_temp_party_2，避免初始战力为零时沿用旧友军份额。手动交换仍走引擎界面。
- `cc_ret_player` 读取同队两个变体，reg50–53 依次为主队、其中伤兵、主队俘虏、直属城堡与城市士兵。村庄和驻地俘虏不在此列。白蔷薇骑士页仅在作弊且有六个俘虏空位时提供测试样本。

### 5.6G　贵族私兵统计

领主槽 2432、2433 在 cc_ret_week 周结防重分支内累加实到人数和招募费。cc_retinue_week.snapshot 供图鉴和政治报告第 15 页共用，调用前先取 cc_ret_status。reg54–57 对应满编率、即时倍率、累计人数及费用，s51 保存状态。家族图鉴另用 reg58–61 和 s52 保存父亲数据。$cc_offset 取 0–2。统计本身不发兵、不扣费。
