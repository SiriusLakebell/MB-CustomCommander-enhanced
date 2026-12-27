# MB-CustomCommander-enhanced

基于《骑马与砍杀：战团》领军者 Custom Commander V1.445 的机制调整项目。

本仓库只包含源码、简繁中文本、配置和编译后的机制文件。需先准备完整的 V1.445 模组副本，保留原有地图、场景、模型、纹理和音频，再将仓库内容覆盖到副本根目录。

## 编译

Windows 下使用 Python 2.7.18，默认路径为 `C:\Python27\python.exe`。运行 `source\build_module.bat` 会直接覆盖上级目录中的编译文件。自动化调用可加 `--no-pause`。

初始基线保留发布版的 TXT。已恢复随附源码中缺失的 10 条升级路线，复编后与发布版的兵种数据一致。开发不要求兼容旧存档。
