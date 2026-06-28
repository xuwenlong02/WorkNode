# 1. 下载全部代码
下载rnt仓库
```wsl
git clone https://gitcode.com/thirdparty-transplant/rnt.git -b br_rnoh0.77
```
下载rntpc_react-native-ble-plx
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-ble-plx.git -b br_rnoh0.77
```
下载rntpc_react-native-nfc-manager
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-nfc-manager.git -b br_rnoh0.77
```
下载rntpc_react-native-camera-kit
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-camera-kit.git -b br_rnoh0.77
```
@STATUS 已完成
# 2. 确定每个库在rnt的项目
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-ble-plx" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-nfc-manager" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-camera-kit" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "async-storage" {} \;
```
OUTPUT: 
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
@STATUS 已完成

# 3. 确认问题并修改代码
@STATUS 未开始

## 3.1 react-native-ble-plx
@LESSON rnt(package_name=react-native-ble-plx, demo_path=./rnt/25P1_2)
@LESSON rn


1. 根据原因修改代码
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"


3. 界面操作步骤
┌─────────────────────────────────────────────────────────────┐
│  步骤 1: 点击 [enable]                                      │
│  → 启用蓝牙模块                                              │
├─────────────────────────────────────────────────────────────┤
│  步骤 2: 点击 [startScan]                                   │
│  → 开始扫描蓝牙设备，扫描到设备后会弹出 Alert               │
├─────────────────────────────────────────────────────────────┤
│  步骤 3: 在 Alert 中点击 [连接]                             │
│  → 调用 connectToDevice，连接成功后 this.device 被赋值       │
├─────────────────────────────────────────────────────────────┤
│  步骤 4: 点击 [discoverAllServicesAndCharacteristicsForDevice] │
│  → 发现设备的服务和特征                                       │
├─────────────────────────────────────────────────────────────┤
│  步骤 5: 现在可以点击 [readRSSIForDevice]                    │
│  → 成功读取 RSSI                                            │
└─────────────────────────────────────────────────────────────┘

@STATUS 正在进行
## 3.2 rntpc_react-native-nfc-manager
@LESSON rnt(package_name=react-native-nfc-manager, demo_path=./rnt/25P1_1)
@STATUS 正在进行
## 3.3 rntpc_react-native-camera-kit
@LESSON rnt(package_name=react-native-camera-kit, demo_path=./rnt/25P1_1)
# 4. 结论处理

##  4.1 问题单：DTS2026061837001

pull-to-refresh requestDisallowInterceptTouchEvent

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/5](https://gitcode.com/thirdparty-transplant/usage-docs/issues/5)

@STATUS 已完成

## 4.2 问题单： DTS2026061834910 

react-native-nfc-manager

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/7](https://gitcode.com/thirdparty-transplant/usage-docs/issues/7)

## 4.3 问题单： DTS2026051517284 

react-native-ble-plx

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/6](https://gitcode.com/thirdparty-transplant/usage-docs/issues/6)

提交PR
[https://gitcode.com/CPF-RN/rnt/pull/1269](https://gitcode.com/CPF-RN/rnt/pull/1269)

## 4.4 问题单： DTS2026061828736 

react-native-camera-kit

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/8](https://gitcode.com/thirdparty-transplant/usage-docs/issues/8)

@STATUS 正在进行
# 1. 下载全部代码
下载rnt仓库
```wsl
git clone https://gitcode.com/thirdparty-transplant/rnt.git -b br_rnoh0.77
```
下载rntpc_react-native-ble-plx
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-ble-plx.git -b br_rnoh0.77
```
下载rntpc_react-native-nfc-manager
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-nfc-manager.git -b br_rnoh0.77
```
下载rntpc_react-native-camera-kit
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-camera-kit.git -b br_rnoh0.77
```
@STATUS 已完成
# 2. 确定每个库在rnt的项目
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-ble-plx" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-nfc-manager" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-camera-kit" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "async-storage" {} \;
```
OUTPUT: 
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
@STATUS 已完成

# 3. 确认问题并修改代码
@STATUS 未开始

## 3.1 react-native-ble-plx
@LESSON rnt(package_name=react-native-ble-plx, demo_path=./rnt/25P1_2)
@LESSON rn


1. 根据原因修改代码
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"


3. 界面操作步骤
┌─────────────────────────────────────────────────────────────┐
│  步骤 1: 点击 [enable]                                      │
│  → 启用蓝牙模块                                              │
├─────────────────────────────────────────────────────────────┤
│  步骤 2: 点击 [startScan]                                   │
│  → 开始扫描蓝牙设备，扫描到设备后会弹出 Alert               │
├─────────────────────────────────────────────────────────────┤
│  步骤 3: 在 Alert 中点击 [连接]                             │
│  → 调用 connectToDevice，连接成功后 this.device 被赋值       │
├─────────────────────────────────────────────────────────────┤
│  步骤 4: 点击 [discoverAllServicesAndCharacteristicsForDevice] │
│  → 发现设备的服务和特征                                       │
├─────────────────────────────────────────────────────────────┤
│  步骤 5: 现在可以点击 [readRSSIForDevice]                    │
│  → 成功读取 RSSI                                            │
└─────────────────────────────────────────────────────────────┘

@STATUS 正在进行
## 3.2 rntpc_react-native-nfc-manager
@LESSON rnt(package_name=react-native-nfc-manager, demo_path=./rnt/25P1_1)
@STATUS 正在进行
## 3.3 rntpc_react-native-camera-kit
@LESSON rnt(package_name=react-native-camera-kit, demo_path=./rnt/25P1_1)
# 4. 结论处理

##  4.1 问题单：DTS2026061837001

pull-to-refresh requestDisallowInterceptTouchEvent

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/5](https://gitcode.com/thirdparty-transplant/usage-docs/issues/5)

@STATUS 已完成

## 4.2 问题单： DTS2026061834910 

react-native-nfc-manager

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/7](https://gitcode.com/thirdparty-transplant/usage-docs/issues/7)

## 4.3 问题单： DTS2026051517284 

react-native-ble-plx

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/6](https://gitcode.com/thirdparty-transplant/usage-docs/issues/6)

提交PR
[https://gitcode.com/CPF-RN/rnt/pull/1269](https://gitcode.com/CPF-RN/rnt/pull/1269)

## 4.4 问题单： DTS2026061828736 

react-native-camera-kit

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/8](https://gitcode.com/thirdparty-transplant/usage-docs/issues/8)

@STATUS 正在进行

# 5 测试

# 1. 下载全部代码
下载rnt仓库
```wsl
git clone https://gitcode.com/thirdparty-transplant/rnt.git -b br_rnoh0.77
```
下载rntpc_react-native-ble-plx
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-ble-plx.git -b br_rnoh0.77
```
下载rntpc_react-native-nfc-manager
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-nfc-manager.git -b br_rnoh0.77
```
下载rntpc_react-native-camera-kit
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-camera-kit.git -b br_rnoh0.77
```
@STATUS 已完成
# 2. 确定每个库在rnt的项目
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-ble-plx" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-nfc-manager" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-camera-kit" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "async-storage" {} \;
```
OUTPUT: 
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
@STATUS 已完成

# 3. 确认问题并修改代码
@STATUS 未开始

## 3.1 react-native-ble-plx
@LESSON rnt(package_name=react-native-ble-plx, demo_path=./rnt/25P1_2)
@LESSON rn


1. 根据原因修改代码
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"


3. 界面操作步骤
┌─────────────────────────────────────────────────────────────┐
│  步骤 1: 点击 [enable]                                      │
│  → 启用蓝牙模块                                              │
├─────────────────────────────────────────────────────────────┤
│  步骤 2: 点击 [startScan]                                   │
│  → 开始扫描蓝牙设备，扫描到设备后会弹出 Alert               │
├─────────────────────────────────────────────────────────────┤
│  步骤 3: 在 Alert 中点击 [连接]                             │
│  → 调用 connectToDevice，连接成功后 this.device 被赋值       │
├─────────────────────────────────────────────────────────────┤
│  步骤 4: 点击 [discoverAllServicesAndCharacteristicsForDevice] │
│  → 发现设备的服务和特征                                       │
├─────────────────────────────────────────────────────────────┤
│  步骤 5: 现在可以点击 [readRSSIForDevice]                    │
│  → 成功读取 RSSI                                            │
└─────────────────────────────────────────────────────────────┘

@STATUS 正在进行
## 3.2 rntpc_react-native-nfc-manager
@LESSON rnt(package_name=react-native-nfc-manager, demo_path=./rnt/25P1_1)
@STATUS 正在进行
## 3.3 rntpc_react-native-camera-kit
@LESSON rnt(package_name=react-native-camera-kit, demo_path=./rnt/25P1_1)
# 4. 结论处理

##  4.1 问题单：DTS2026061837001

pull-to-refresh requestDisallowInterceptTouchEvent

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/5](https://gitcode.com/thirdparty-transplant/usage-docs/issues/5)

@STATUS 已完成

## 4.2 问题单： DTS2026061834910 

react-native-nfc-manager

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/7](https://gitcode.com/thirdparty-transplant/usage-docs/issues/7)

## 4.3 问题单： DTS2026051517284 

react-native-ble-plx

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/6](https://gitcode.com/thirdparty-transplant/usage-docs/issues/6)

提交PR
[https://gitcode.com/CPF-RN/rnt/pull/1269](https://gitcode.com/CPF-RN/rnt/pull/1269)

## 4.4 问题单： DTS2026061828736 

react-native-camera-kit

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/8](https://gitcode.com/thirdparty-transplant/usage-docs/issues/8)

@STATUS 正在进行
# 1. 下载全部代码
下载rnt仓库
```wsl
git clone https://gitcode.com/thirdparty-transplant/rnt.git -b br_rnoh0.77
```
下载rntpc_react-native-ble-plx
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-ble-plx.git -b br_rnoh0.77
```
下载rntpc_react-native-nfc-manager
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-nfc-manager.git -b br_rnoh0.77
```
下载rntpc_react-native-camera-kit
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-camera-kit.git -b br_rnoh0.77
```
@STATUS 已完成
# 2. 确定每个库在rnt的项目
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-ble-plx" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-nfc-manager" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-camera-kit" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "async-storage" {} \;
```
OUTPUT: 
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
@STATUS 已完成

# 3. 确认问题并修改代码
@STATUS 未开始

## 3.1 react-native-ble-plx
@LESSON rnt(package_name=react-native-ble-plx, demo_path=./rnt/25P1_2)
@LESSON rn


1. 根据原因修改代码
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"


3. 界面操作步骤
┌─────────────────────────────────────────────────────────────┐
│  步骤 1: 点击 [enable]                                      │
│  → 启用蓝牙模块                                              │
├─────────────────────────────────────────────────────────────┤
│  步骤 2: 点击 [startScan]                                   │
│  → 开始扫描蓝牙设备，扫描到设备后会弹出 Alert               │
├─────────────────────────────────────────────────────────────┤
│  步骤 3: 在 Alert 中点击 [连接]                             │
│  → 调用 connectToDevice，连接成功后 this.device 被赋值       │
├─────────────────────────────────────────────────────────────┤
│  步骤 4: 点击 [discoverAllServicesAndCharacteristicsForDevice] │
│  → 发现设备的服务和特征                                       │
├─────────────────────────────────────────────────────────────┤
│  步骤 5: 现在可以点击 [readRSSIForDevice]                    │
│  → 成功读取 RSSI                                            │
└─────────────────────────────────────────────────────────────┘

@STATUS 正在进行
## 3.2 rntpc_react-native-nfc-manager
@LESSON rnt(package_name=react-native-nfc-manager, demo_path=./rnt/25P1_1)
@STATUS 正在进行
## 3.3 rntpc_react-native-camera-kit
@LESSON rnt(package_name=react-native-camera-kit, demo_path=./rnt/25P1_1)
# 4. 结论处理

##  4.1 问题单：DTS2026061837001

pull-to-refresh requestDisallowInterceptTouchEvent

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/5](https://gitcode.com/thirdparty-transplant/usage-docs/issues/5)

@STATUS 已完成

## 4.2 问题单： DTS2026061834910 

react-native-nfc-manager

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/7](https://gitcode.com/thirdparty-transplant/usage-docs/issues/7)

## 4.3 问题单： DTS2026051517284 

react-native-ble-plx

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/6](https://gitcode.com/thirdparty-transplant/usage-docs/issues/6)

提交PR
[https://gitcode.com/CPF-RN/rnt/pull/1269](https://gitcode.com/CPF-RN/rnt/pull/1269)

## 4.4 问题单： DTS2026061828736 

react-native-camera-kit

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/8](https://gitcode.com/thirdparty-transplant/usage-docs/issues/8)

@STATUS 正在进行



# 1. 下载全部代码
下载rnt仓库
```wsl
git clone https://gitcode.com/thirdparty-transplant/rnt.git -b br_rnoh0.77
```
下载rntpc_react-native-ble-plx
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-ble-plx.git -b br_rnoh0.77
```
下载rntpc_react-native-nfc-manager
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-nfc-manager.git -b br_rnoh0.77
```
下载rntpc_react-native-camera-kit
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-camera-kit.git -b br_rnoh0.77
```
@STATUS 已完成
# 2. 确定每个库在rnt的项目
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-ble-plx" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-nfc-manager" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-camera-kit" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "async-storage" {} \;
```
OUTPUT: 
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
@STATUS 已完成

# 3. 确认问题并修改代码
@STATUS 未开始

## 3.1 react-native-ble-plx
@LESSON rnt(package_name=react-native-ble-plx, demo_path=./rnt/25P1_2)
@LESSON rn


1. 根据原因修改代码
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"


3. 界面操作步骤
┌─────────────────────────────────────────────────────────────┐
│  步骤 1: 点击 [enable]                                      │
│  → 启用蓝牙模块                                              │
├─────────────────────────────────────────────────────────────┤
│  步骤 2: 点击 [startScan]                                   │
│  → 开始扫描蓝牙设备，扫描到设备后会弹出 Alert               │
├─────────────────────────────────────────────────────────────┤
│  步骤 3: 在 Alert 中点击 [连接]                             │
│  → 调用 connectToDevice，连接成功后 this.device 被赋值       │
├─────────────────────────────────────────────────────────────┤
│  步骤 4: 点击 [discoverAllServicesAndCharacteristicsForDevice] │
│  → 发现设备的服务和特征                                       │
├─────────────────────────────────────────────────────────────┤
│  步骤 5: 现在可以点击 [readRSSIForDevice]                    │
│  → 成功读取 RSSI                                            │
└─────────────────────────────────────────────────────────────┘

@STATUS 正在进行
## 3.2 rntpc_react-native-nfc-manager
@LESSON rnt(package_name=react-native-nfc-manager, demo_path=./rnt/25P1_1)
@STATUS 正在进行
## 3.3 rntpc_react-native-camera-kit
@LESSON rnt(package_name=react-native-camera-kit, demo_path=./rnt/25P1_1)
# 4. 结论处理

##  4.1 问题单：DTS2026061837001

pull-to-refresh requestDisallowInterceptTouchEvent

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/5](https://gitcode.com/thirdparty-transplant/usage-docs/issues/5)

@STATUS 已完成

## 4.2 问题单： DTS2026061834910 

react-native-nfc-manager

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/7](https://gitcode.com/thirdparty-transplant/usage-docs/issues/7)

## 4.3 问题单： DTS2026051517284 

react-native-ble-plx

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/6](https://gitcode.com/thirdparty-transplant/usage-docs/issues/6)

提交PR
[https://gitcode.com/CPF-RN/rnt/pull/1269](https://gitcode.com/CPF-RN/rnt/pull/1269)

## 4.4 问题单： DTS2026061828736 

react-native-camera-kit

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/8](https://gitcode.com/thirdparty-transplant/usage-docs/issues/8)

@STATUS 正在进行
# 1. 下载全部代码
下载rnt仓库
```wsl
git clone https://gitcode.com/thirdparty-transplant/rnt.git -b br_rnoh0.77
```
下载rntpc_react-native-ble-plx
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-ble-plx.git -b br_rnoh0.77
```
下载rntpc_react-native-nfc-manager
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-nfc-manager.git -b br_rnoh0.77
```
下载rntpc_react-native-camera-kit
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-camera-kit.git -b br_rnoh0.77
```
@STATUS 已完成
# 2. 确定每个库在rnt的项目
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-ble-plx" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-nfc-manager" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-camera-kit" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "async-storage" {} \;
```
OUTPUT: 
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
@STATUS 已完成

# 3. 确认问题并修改代码
@STATUS 未开始

## 3.1 react-native-ble-plx
@LESSON rnt(package_name=react-native-ble-plx, demo_path=./rnt/25P1_2)
@LESSON rn


1. 根据原因修改代码
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"


3. 界面操作步骤
┌─────────────────────────────────────────────────────────────┐
│  步骤 1: 点击 [enable]                                      │
│  → 启用蓝牙模块                                              │
├─────────────────────────────────────────────────────────────┤
│  步骤 2: 点击 [startScan]                                   │
│  → 开始扫描蓝牙设备，扫描到设备后会弹出 Alert               │
├─────────────────────────────────────────────────────────────┤
│  步骤 3: 在 Alert 中点击 [连接]                             │
│  → 调用 connectToDevice，连接成功后 this.device 被赋值       │
├─────────────────────────────────────────────────────────────┤
│  步骤 4: 点击 [discoverAllServicesAndCharacteristicsForDevice] │
│  → 发现设备的服务和特征                                       │
├─────────────────────────────────────────────────────────────┤
│  步骤 5: 现在可以点击 [readRSSIForDevice]                    │
│  → 成功读取 RSSI                                            │
└─────────────────────────────────────────────────────────────┘

@STATUS 正在进行
## 3.2 rntpc_react-native-nfc-manager
@LESSON rnt(package_name=react-native-nfc-manager, demo_path=./rnt/25P1_1)
@STATUS 正在进行
## 3.3 rntpc_react-native-camera-kit
@LESSON rnt(package_name=react-native-camera-kit, demo_path=./rnt/25P1_1)
# 4. 结论处理

##  4.1 问题单：DTS2026061837001

pull-to-refresh requestDisallowInterceptTouchEvent

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/5](https://gitcode.com/thirdparty-transplant/usage-docs/issues/5)

@STATUS 已完成

## 4.2 问题单： DTS2026061834910 

react-native-nfc-manager

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/7](https://gitcode.com/thirdparty-transplant/usage-docs/issues/7)

## 4.3 问题单： DTS2026051517284 

react-native-ble-plx

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/6](https://gitcode.com/thirdparty-transplant/usage-docs/issues/6)

提交PR
[https://gitcode.com/CPF-RN/rnt/pull/1269](https://gitcode.com/CPF-RN/rnt/pull/1269)

## 4.4 问题单： DTS2026061828736 

react-native-camera-kit

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/8](https://gitcode.com/thirdparty-transplant/usage-docs/issues/8)

@STATUS 正在进行

# 5 测试

# 1. 下载全部代码
下载rnt仓库
```wsl
git clone https://gitcode.com/thirdparty-transplant/rnt.git -b br_rnoh0.77
```
下载rntpc_react-native-ble-plx
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-ble-plx.git -b br_rnoh0.77
```
下载rntpc_react-native-nfc-manager
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-nfc-manager.git -b br_rnoh0.77
```
下载rntpc_react-native-camera-kit
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-camera-kit.git -b br_rnoh0.77
```
@STATUS 已完成
# 2. 确定每个库在rnt的项目
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-ble-plx" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-nfc-manager" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-camera-kit" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "async-storage" {} \;
```
OUTPUT: 
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
@STATUS 已完成

# 3. 确认问题并修改代码
@STATUS 未开始

## 3.1 react-native-ble-plx
@LESSON rnt(package_name=react-native-ble-plx, demo_path=./rnt/25P1_2)
@LESSON rn


1. 根据原因修改代码
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"


3. 界面操作步骤
┌─────────────────────────────────────────────────────────────┐
│  步骤 1: 点击 [enable]                                      │
│  → 启用蓝牙模块                                              │
├─────────────────────────────────────────────────────────────┤
│  步骤 2: 点击 [startScan]                                   │
│  → 开始扫描蓝牙设备，扫描到设备后会弹出 Alert               │
├─────────────────────────────────────────────────────────────┤
│  步骤 3: 在 Alert 中点击 [连接]                             │
│  → 调用 connectToDevice，连接成功后 this.device 被赋值       │
├─────────────────────────────────────────────────────────────┤
│  步骤 4: 点击 [discoverAllServicesAndCharacteristicsForDevice] │
│  → 发现设备的服务和特征                                       │
├─────────────────────────────────────────────────────────────┤
│  步骤 5: 现在可以点击 [readRSSIForDevice]                    │
│  → 成功读取 RSSI                                            │
└─────────────────────────────────────────────────────────────┘

@STATUS 正在进行
## 3.2 rntpc_react-native-nfc-manager
@LESSON rnt(package_name=react-native-nfc-manager, demo_path=./rnt/25P1_1)
@STATUS 正在进行
## 3.3 rntpc_react-native-camera-kit
@LESSON rnt(package_name=react-native-camera-kit, demo_path=./rnt/25P1_1)
# 4. 结论处理

##  4.1 问题单：DTS2026061837001

pull-to-refresh requestDisallowInterceptTouchEvent

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/5](https://gitcode.com/thirdparty-transplant/usage-docs/issues/5)

@STATUS 已完成

## 4.2 问题单： DTS2026061834910 

react-native-nfc-manager

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/7](https://gitcode.com/thirdparty-transplant/usage-docs/issues/7)

## 4.3 问题单： DTS2026051517284 

react-native-ble-plx

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/6](https://gitcode.com/thirdparty-transplant/usage-docs/issues/6)

提交PR
[https://gitcode.com/CPF-RN/rnt/pull/1269](https://gitcode.com/CPF-RN/rnt/pull/1269)

## 4.4 问题单： DTS2026061828736 

react-native-camera-kit

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/8](https://gitcode.com/thirdparty-transplant/usage-docs/issues/8)

@STATUS 正在进行
# 1. 下载全部代码
下载rnt仓库
```wsl
git clone https://gitcode.com/thirdparty-transplant/rnt.git -b br_rnoh0.77
```
下载rntpc_react-native-ble-plx
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-ble-plx.git -b br_rnoh0.77
```
下载rntpc_react-native-nfc-manager
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-nfc-manager.git -b br_rnoh0.77
```
下载rntpc_react-native-camera-kit
```wsl
git clone https://gitcode.com/thirdparty-transplant/rntpc_react-native-camera-kit.git -b br_rnoh0.77
```
@STATUS 已完成
# 2. 确定每个库在rnt的项目
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-ble-plx" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-nfc-manager" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "react-native-camera-kit" {} \;
```
```wsl
find ./rnt -name "package.json" -exec grep -nwH "async-storage" {} \;
```
OUTPUT: 
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
./rnt/25P1_1/package.json:66:    "@react-native-ohos/react-native-nfc-manager": "3.16.2"
@STATUS 已完成

# 3. 确认问题并修改代码
@STATUS 未开始

## 3.1 react-native-ble-plx
@LESSON rnt(package_name=react-native-ble-plx, demo_path=./rnt/25P1_2)
@LESSON rn


1. 根据原因修改代码
./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"


3. 界面操作步骤
┌─────────────────────────────────────────────────────────────┐
│  步骤 1: 点击 [enable]                                      │
│  → 启用蓝牙模块                                              │
├─────────────────────────────────────────────────────────────┤
│  步骤 2: 点击 [startScan]                                   │
│  → 开始扫描蓝牙设备，扫描到设备后会弹出 Alert               │
├─────────────────────────────────────────────────────────────┤
│  步骤 3: 在 Alert 中点击 [连接]                             │
│  → 调用 connectToDevice，连接成功后 this.device 被赋值       │
├─────────────────────────────────────────────────────────────┤
│  步骤 4: 点击 [discoverAllServicesAndCharacteristicsForDevice] │
│  → 发现设备的服务和特征                                       │
├─────────────────────────────────────────────────────────────┤
│  步骤 5: 现在可以点击 [readRSSIForDevice]                    │
│  → 成功读取 RSSI                                            │
└─────────────────────────────────────────────────────────────┘

@STATUS 正在进行
## 3.2 rntpc_react-native-nfc-manager
@LESSON rnt(package_name=react-native-nfc-manager, demo_path=./rnt/25P1_1)
@STATUS 正在进行
## 3.3 rntpc_react-native-camera-kit
@LESSON rnt(package_name=react-native-camera-kit, demo_path=./rnt/25P1_1)
# 4. 结论处理

##  4.1 问题单：DTS2026061837001

pull-to-refresh requestDisallowInterceptTouchEvent

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/5](https://gitcode.com/thirdparty-transplant/usage-docs/issues/5)

@STATUS 已完成

## 4.2 问题单： DTS2026061834910 

react-native-nfc-manager

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/7](https://gitcode.com/thirdparty-transplant/usage-docs/issues/7)

## 4.3 问题单： DTS2026051517284 

react-native-ble-plx

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/6](https://gitcode.com/thirdparty-transplant/usage-docs/issues/6)

提交PR
[https://gitcode.com/CPF-RN/rnt/pull/1269](https://gitcode.com/CPF-RN/rnt/pull/1269)

## 4.4 问题单： DTS2026061828736 

react-native-camera-kit

[https://gitcode.com/thirdparty-transplant/usage-docs/issues/8](https://gitcode.com/thirdparty-transplant/usage-docs/issues/8)

@STATUS 正在进行




