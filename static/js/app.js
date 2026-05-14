const API_BASE = "/api";
let currentGameId = null;
let currentGameData = null;

// 全局弹窗函数
function showToast(message) {
    const toast = document.getElementById('toast');
    const content = document.getElementById('toast-content');
    const btn = document.getElementById('toast-btn');
    
    content.textContent = message;
    toast.classList.remove('hidden');
    
    const closeToast = () => {
        toast.classList.add('hidden');
        btn.removeEventListener('click', closeToast);
    };
    
    btn.addEventListener('click', closeToast);
}

// Loading控制函数
function showLoading(text = "魔法正在生成剧情") {
    const loading = document.createElement('div');
    loading.id = 'global-loading';
    loading.className = 'loading-overlay';
    loading.innerHTML = `
        <div class="magic-circle"></div>
        <div class="loading-text">${text}</div>
    `;
    document.body.appendChild(loading);
}

function hideLoading() {
    const loading = document.getElementById('global-loading');
    if (loading) {
        loading.remove();
    }
}

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('start-btn').addEventListener('click', startGame);
    document.getElementById('save-btn').addEventListener('click', manualSaveGame);
    document.getElementById('back-btn').addEventListener('click', backToStart);
    document.getElementById('back-to-start').addEventListener('click', backToStart);
    
    // 添加读取存档按钮
    const loadBtn = document.createElement('button');
    loadBtn.id = 'load-saves-btn';
    loadBtn.className = 'w-full bg-slate-700/70 hover:bg-slate-600 text-white font-semibold py-3 px-6 rounded-lg transition-all duration-300 mb-4';
    loadBtn.textContent = '📂 读取存档';
    loadBtn.addEventListener('click', showLoadScreen);
    document.querySelector('#start-screen .w-full').prepend(loadBtn);
});

// 显示存档界面
function showLoadScreen() {
    const container = document.getElementById('saves-list');
    container.innerHTML = `
        <div class="min-h-[50vh] flex flex-col justify-center items-center space-y-6">
            <h2 class="text-2xl font-bold text-amber-200 text-center">输入6位存档码读取进度</h2>
            <input type="text" id="save-code-input" class="w-full max-w-sm bg-slate-700/70 border border-slate-600 rounded-lg px-4 py-4 text-center text-2xl uppercase tracking-widest" placeholder="A8S2D5" maxlength="6">
            <button id="load-by-code-btn" class="w-full max-w-sm bg-amber-600 hover:bg-amber-500 text-white font-semibold py-4 rounded-lg text-lg">读取存档</button>
        </div>
    `;

    // 绑定存档码读取事件
    document.getElementById('load-by-code-btn').addEventListener('click', async () => {
        const code = document.getElementById('save-code-input').value.trim().toUpperCase();
        if (!code || code.length !== 6) {
            showToast("请输入6位有效存档码");
            return;
        }

        try {
            showLoading('正在读取存档');
            const res = await fetch(`${API_BASE}/game/load`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ save_code: code })
            });

            if (!res.ok) {
                const err = await res.json();
                throw new Error(err.detail || "存档不存在");
            }

            const data = await res.json();
            hideLoading();

            // 恢复游戏数据
            currentGameId = data.game_id;
            currentGameData = {
                game_id: data.game_id,
                world_setting: data.world_setting,
                character: data.character,
                model: data.model,
                history: data.history,
                created_at: new Date().toISOString(),
                save_code: code
            };

            // 更新右上角存档码
            const saveBtn = document.getElementById('save-btn');
            saveBtn.textContent = `📝 ${code}`;
            saveBtn.title = '点击复制存档码';
            saveBtn.onclick = () => {
                navigator.clipboard.writeText(code);
                showToast('存档码已复制到剪贴板🎉');
            };

            // 跳转到游戏界面
            document.getElementById('load-screen').classList.add('hidden');
            document.getElementById('game-screen').classList.remove('hidden');

            // 显示最新剧情
            const container = document.getElementById('story-container');
            container.innerHTML = '';
            const lastStory = data.history[data.history.length - 1];
            const storyEl = document.createElement('div');
            storyEl.className = 'text-base md:text-lg leading-relaxed px-1 py-2 max-w-full';
            storyEl.textContent = lastStory.replace(/【选项\d+：.+?】/g, '');
            container.appendChild(storyEl);

            // 显示选项（如果存档里没有选项则基于当前故事生成）
            const choices = lastStory.match(/【选项\d+：.+?】/g) || [];
            if (choices.length === 0) {
                showToast("存档加载成功，基于当前故事生成互动选项中...");
                const loadChoices = async () => {
                    try {
                        const res = await fetch(`${API_BASE}/game/choice`, {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ game_id: currentGameId, choice: '继续游戏' })
                        });
                        if (!res.ok) throw new Error("生成选项失败");
                        const nd = await res.json();
                        // 提取新生成的选项部分
                        const newChoices = nd.story.match(/【选项\d+：.+?】/g) || [];
                        if (newChoices.length > 0) {
                            showChoices(newChoices.map(c => c.replace(/【|】/g, '')));
                        }
                    } catch (e) {
                        showToast("选项生成失败，请重新读取存档");
                    }
                };
                loadChoices();
            } else {
                showChoices(choices.map(c => c.replace(/【|】/g, '')));
            }

        } catch (e) {
            hideLoading();
            showToast(e.message);
        }
    });

    document.getElementById('start-screen').classList.add('hidden');
    document.getElementById('load-screen').classList.remove('hidden');
}

// 继续上次游戏
function resumeGame() {
    const gameData = JSON.parse(localStorage.getItem('current_game'));
    currentGameId = gameData.game_id;
    currentGameData = gameData;
    
    document.getElementById('start-screen').classList.add('hidden');
    document.getElementById('game-screen').classList.remove('hidden');
    
    // 渲染历史剧情
    const container = document.getElementById('story-container');
    container.innerHTML = '';
    gameData.history.forEach((item, index) => {
        if (!item.startsWith('玩家选择：')) {
            const storyEl = document.createElement('div');
            storyEl.className = 'text-lg md:text-xl leading-relaxed px-1 py-2 max-w-full';
            storyEl.textContent = item.replace(/【选项\d+：.+?】/g, '');
            container.appendChild(storyEl);
        }
    });
    
    // 显示最后剧情的选项
    const lastStory = gameData.history[gameData.history.length - 1];
    const choices = lastStory.match(/【选项\d+：.+?】/g) || [];
    showChoices(choices.map(c => c.replace(/【|】/g, '')));
    
    window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });
}

// 加载存档
function loadSave(index) {
    const saves = JSON.parse(localStorage.getItem('game_saves')) || [];
    const saveData = saves[index];
    
    currentGameId = saveData.game_id;
    currentGameData = saveData;
    
    // 恢复到后端内存
    fetch(`${API_BASE}/game/start`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
            world_setting: saveData.world_setting, 
            character: saveData.character,
            model: saveData.model
        })
    }).then(res => res.json()).then(data => {
        currentGameId = data.game_id;
        currentGameData.game_id = data.game_id;
        currentGameData.history = data.story ? [data.story, ...saveData.history.slice(1)] : saveData.history;
        
        document.getElementById('load-screen').classList.add('hidden');
        document.getElementById('game-screen').classList.remove('hidden');
        
        // 渲染历史剧情
        const container = document.getElementById('story-container');
        container.innerHTML = '';
        currentGameData.history.forEach((item) => {
            if (!item.startsWith('玩家选择：')) {
                const storyEl = document.createElement('div');
                storyEl.className = 'text-lg md:text-xl leading-relaxed px-1 py-2 max-w-full';
                storyEl.textContent = item.replace(/【选项\d+：.+?】/g, '');
                container.appendChild(storyEl);
            }
        });
        
        // 显示最后剧情的选项
        const lastStory = currentGameData.history[currentGameData.history.length - 1];
        const choices = lastStory.match(/【选项\d+：.+?】/g) || [];
        showChoices(choices.map(c => c.replace(/【|】/g, '')));
        
        window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });
    });
}

// 删除存档
function deleteSave(index) {
    if (confirm('确定要删除这个存档吗？')) {
        const saves = JSON.parse(localStorage.getItem('game_saves')) || [];
        saves.splice(index, 1);
        localStorage.setItem('game_saves', JSON.stringify(saves));
        showLoadScreen();
    }
}

async function startGame() {
    const model = document.getElementById('ai-model').value;
    const worldSetting = document.getElementById('world-setting').value.trim();
    const character = document.getElementById('character').value.trim();

    // 前端基础校验
    if (!worldSetting || worldSetting.length < 5) {
        showToast("请填写有效的故事背景设定，至少5个字哦");
        return;
    }
    if (!character || character.length < 3) {
        showToast("请填写有效的角色设定，至少3个字哦");
        return;
    }
    // 简单检测乱输入：重复字符超过80%直接拒绝
    const checkRepeat = (text) => {
        const charCount = {};
        for (let c of text) charCount[c] = (charCount[c] || 0) + 1;
        const maxCount = Math.max(...Object.values(charCount));
        return maxCount / text.length > 0.8;
    };
    if (checkRepeat(worldSetting) || checkRepeat(character)) {
        showToast("请不要输入无意义的重复内容哦，好好设定你的冒险世界吧~");
        return;
    }

    // 显示加载动画
    showLoading("正在打开异世界传送门");
    
    try {
        const res = await fetch(`${API_BASE}/game/start`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                world_setting: worldSetting, 
                character: character,
                model: model
            })
        });

        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || "世界创建失败，请重试");
        }
        
        const data = await res.json();
        // 隐藏加载动画
        hideLoading();
        currentGameId = data.game_id;
        currentGameData = {
            game_id: data.game_id,
            world_setting: worldSetting,
            character: character,
            model: model,
            history: [data.story],
            created_at: new Date().toISOString(),
            save_code: data.save_code
        };

        document.getElementById('start-screen').classList.add('hidden');
        document.getElementById('game-screen').classList.remove('hidden');

        // 替换右上角按钮为存档码
        const saveBtn = document.getElementById('save-btn');
        saveBtn.textContent = `📝 ${data.save_code}`;
        saveBtn.title = '点击复制存档码';
        saveBtn.onclick = () => {
            navigator.clipboard.writeText(data.save_code);
            showToast('存档码已复制到剪贴板🎉');
        };

        showStory(data.story);
        
        // 自动保存到临时存档
        autoSaveGame();
    } catch (e) {
        hideLoading();
        showToast(e.message);
    }
}

// 打字机效果函数
async function typeWriter(element, text, speed = 50) {
    const storyContainer = document.getElementById('story-container');
    element.textContent = '';
    for (let i = 0; i < text.length; i++) {
        element.textContent += text.charAt(i);
        // 滚动故事容器到底部
        storyContainer.scrollTop = storyContainer.scrollHeight;
        await new Promise(resolve => setTimeout(resolve, speed));
    }
}

function showStory(text) {
    const container = document.getElementById('story-container');
    // 创建新的故事元素
    const storyEl = document.createElement('div');
    storyEl.className = 'text-base md:text-lg leading-relaxed px-1 py-2 max-w-full';
    container.appendChild(storyEl);
    
    // 提取选项
    const choices = text.match(/【选项\d+：.+?】/g) || [];
    const pureText = text.replace(/【选项\d+：.+?】/g, '');
    
    // 打字机效果展示剧情
    typeWriter(storyEl, pureText).then(() => {
        // 展示选项
        if (choices.length > 0) {
            showChoices(choices.map(c => c.replace(/【|】/g, '')));
        } else {
            // 如果没有选项，尝试基于当前故事生成选项
            generateChoicesFromCurrentStory();
        }
    });
}

// 基于当前故事生成选项
function generateChoicesFromCurrentStory() {
    if (!currentGameId) return;
    
    const loadChoices = async () => {
        try {
            const res = await fetch(`${API_BASE}/game/choice`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ game_id: currentGameId, choice: '继续游戏' })
            });
            if (!res.ok) throw new Error("生成选项失败");
            const nd = await res.json();
            const newChoices = nd.story.match(/【选项\d+：.+?】/g) || [];
            if (newChoices.length > 0) {
                // 将新故事添加到历史
                currentGameData.history.push(nd.story);
                // 显示新故事内容
                const container = document.getElementById('story-container');
                const storyEl = document.createElement('div');
                storyEl.className = 'text-base md:text-lg leading-relaxed px-1 py-2 max-w-full';
                const pureText = nd.story.replace(/【选项\d+：.+?】/g, '');
                storyEl.textContent = pureText;
                container.appendChild(storyEl);
                // 显示选项
                showChoices(newChoices.map(c => c.replace(/【|】/g, '')));
            }
        } catch (e) {
            showToast("选项生成失败，请重试");
        }
    };
    loadChoices();
}

function showChoices(choices) {
    const container = document.getElementById('choices-container');
    container.innerHTML = '';
    
    choices.forEach((choice, index) => {
        const btn = document.createElement('button');
        btn.className = 'w-full bg-slate-700/80 hover:bg-slate-600 text-left px-4 py-3 rounded-lg transition-all';
        btn.textContent = choice;
        
        btn.addEventListener('click', async () => {
            // 清空选项，显示加载
            container.innerHTML = `
                <div class="text-center text-amber-300 py-4 loading-text-inline">
                    故事生成中<span class="dots">...</span>
                </div>
            `;
            
            try {
                const res = await fetch(`${API_BASE}/game/choice`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ game_id: currentGameId, choice: choice })
                });

                if (!res.ok) {
                    const err = await res.json();
                    throw new Error(err.detail || "剧情生成失败，请重试");
                }
                
                const data = await res.json();
                
                // 更新游戏数据
                currentGameData.history.push(`玩家选择：${choice}`);
                currentGameData.history.push(data.story);
                
                // 显示新剧情（包含选项）
                displayNewStory(data.story);
                
                // 自动存档
                autoSaveGame();
            } catch (e) {
                showToast(e.message);
                // 恢复选项
                showChoices(choices);
            }
        });
        
        container.appendChild(btn);
    });
}

// 显示新故事（用于选项点击后）
function displayNewStory(text) {
    const container = document.getElementById('story-container');
    const storyEl = document.createElement('div');
    storyEl.className = 'text-base md:text-lg leading-relaxed px-1 py-2 max-w-full';
    container.appendChild(storyEl);
    
    // 提取选项
    const choices = text.match(/【选项\d+：.+?】/g) || [];
    const pureText = text.replace(/【选项\d+：.+?】/g, '');
    
    // 打字机效果展示剧情
    typeWriter(storyEl, pureText).then(() => {
        // 展示选项
        if (choices.length > 0) {
            showChoices(choices.map(c => c.replace(/【|】/g, '')));
        } else {
            // 如果没有选项，尝试生成选项
            generateChoicesFromCurrentStory();
        }
    });
}

// 手动保存游戏
function manualSaveGame() {
    const saves = JSON.parse(localStorage.getItem('game_saves')) || [];
    const saveData = {
        ...currentGameData,
        save_time: new Date().toISOString()
    };
    saves.push(saveData);
    localStorage.setItem('game_saves', JSON.stringify(saves));
    showToast("存档已保存！");
}

// 自动保存游戏
function autoSaveGame() {
    localStorage.setItem('current_game', JSON.stringify(currentGameData));
}

// 返回主菜单
function backToStart() {
    if (confirm("确定要返回主菜单吗？当前进度会自动保存哦~")) {
        autoSaveGame();
        // 清空游戏数据
        currentGameId = null;
        currentGameData = null;
        // 清空界面
        document.getElementById('story-container').innerHTML = '';
        document.getElementById('choices-container').innerHTML = '';
        // 切换界面
        document.getElementById('game-screen').classList.add('hidden');
        document.getElementById('load-screen').classList.add('hidden');
        document.getElementById('start-screen').classList.remove('hidden');
        // 重置保存按钮
        const saveBtn = document.getElementById('save-btn');
        saveBtn.textContent = '💾 保存进度';
        saveBtn.onclick = manualSaveGame;
    }
}