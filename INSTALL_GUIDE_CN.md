# Task Loop 安装指南（中文）

## 问题：启动不了

如果遇到 "ERR_CONNECTION_REFUSED" 错误，通常是因为：
1. Python 未安装
2. 依赖包未安装
3. 虚拟环境未创建
4. 服务器未启动

## 解决步骤

### 步骤 1: 安装 Python

1. **下载 Python**
   - 访问 https://www.python.org/downloads/
   - 下载 Python 3.8 或更高版本（推荐 3.11）
   - **重要**：安装时勾选 "Add Python to PATH"

2. **验证安装**
   打开新的命令提示符或 PowerShell，运行：
   ```powershell
   python --version
   ```
   应该显示类似：`Python 3.11.x`

### 步骤 2: 安装项目依赖

在项目目录中运行：

**方法 A: 使用 setup.bat（推荐）**
```powershell
.\setup.bat
```

**方法 B: 手动安装**
```powershell
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
.\venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 步骤 3: 启动服务器

```powershell
# 确保虚拟环境已激活（命令提示符前应该有 (venv)）
.\venv\Scripts\activate

# 启动服务器
python app.py
```

应该看到类似输出：
```
 * Running on http://0.0.0.0:5000
```

### 步骤 4: 访问应用

打开浏览器，访问：`http://localhost:5000`

## 常见问题

### 问题 1: "python 不是内部或外部命令"
**解决**：
- 重新安装 Python，确保勾选 "Add Python to PATH"
- 或使用完整路径：`C:\Python311\python.exe`

### 问题 2: "pip 不是内部或外部命令"
**解决**：
- 确保 Python 已正确安装
- 尝试：`python -m pip install -r requirements.txt`

### 问题 3: "端口 5000 已被占用"
**解决**：
- 修改 `app.py` 最后一行，改为其他端口：
  ```python
  socketio.run(app, debug=True, host='0.0.0.0', port=5001)
  ```
- 或关闭占用 5000 端口的程序

### 问题 4: "ModuleNotFoundError"
**解决**：
- 确保虚拟环境已激活
- 重新安装依赖：`pip install -r requirements.txt`

### 问题 5: 虚拟环境激活失败
**解决**：
- 如果 PowerShell 报错，运行：
  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  ```
- 然后重新激活虚拟环境

## 快速检查清单

- [ ] Python 3.8+ 已安装
- [ ] Python 已添加到 PATH
- [ ] 虚拟环境已创建（`venv` 文件夹存在）
- [ ] 依赖已安装（`pip list` 显示 Flask 等包）
- [ ] 虚拟环境已激活（命令提示符前有 `(venv)`）
- [ ] 服务器正在运行（看到 "Running on..." 消息）
- [ ] 浏览器访问 `http://localhost:5000`

## 需要帮助？

如果以上步骤都无法解决问题，请提供：
1. Python 版本：`python --version`
2. 错误信息截图
3. 完整的错误日志

