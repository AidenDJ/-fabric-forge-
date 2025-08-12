#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fabric Mod Forge 版本下载器 - 最终优化版
整合所有功能：平台选择、API设置、智能搜索
"""

import os
import re
import json
import requests
import time
from pathlib import Path
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('mod_downloader.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class ModDownloader:
    def __init__(self):
        self.fabric_mods_dir = Path("fabric_mods")
        self.forge_mods_dir = Path("forge_mods")
        self.downloaded_mods = set()
        
        # 确保目录存在
        self.forge_mods_dir.mkdir(exist_ok=True)
        
        # API 配置
        self.curseforge_api_key = os.getenv("CURSEFORGE_API_KEY", "")
        self.curseforge_base_url = "https://api.curseforge.com/v1"
        self.modrinth_base_url = "https://api.modrinth.com/v2"
        
        # 请求头
        self.curseforge_headers = {
            "Accept": "application/json",
            "x-api-key": self.curseforge_api_key
        } if self.curseforge_api_key else {}
        
        self.modrinth_headers = {
            "Accept": "application/json"
        }
        
        # 常见 mod 名称映射（基于 MC百科 数据）
        self.mod_name_mapping = {
            # 基础映射
            'waystones': 'waystones',
            'ftb-teams': 'ftb-teams',
            'ftb-quests': 'ftb-quests',
            'jeed': 'jei-enchantment-descriptions',
            'mcw-roofs': 'macaws-roofs',
            'mcw-fences': 'macaws-fences-and-walls',
            'mcw-bridges': 'macaws-bridges',
            'mcw-paintings': 'macaws-paintings',
            'mcw-windows': 'macaws-windows',
            'roughly-enough-items': 'roughly-enough-items',
            'xaeros-world-map': 'xaeros-world-map',
            'xaeros-minimap': 'xaeros-minimap',
            
            # YUNG's mods
            'yungs-better-nether-fortresses': 'yungs-better-nether-fortresses',
            'yungs-better-jungle-temples': 'yungs-better-jungle-temples',
            'yungs-better-dungeons': 'yungs-better-dungeons',
            'yungs-better-end-island': 'yungs-better-end-island',
            'yungs-better-desert-temples': 'yungs-better-desert-temples',
            'yungs-better-ocean-monuments': 'yungs-better-ocean-monuments',
            
            # 中文名称映射
            'ftb teams': 'ftb-teams',
            'ftb quests': 'ftb-quests',
            'jei enchantment descriptions': 'jei-enchantment-descriptions',
            'macaws roofs': 'macaws-roofs',
            'macaws fences': 'macaws-fences-and-walls',
            'macaws bridges': 'macaws-bridges',
            'macaws paintings': 'macaws-paintings',
            'macaws windows': 'macaws-windows',
            
            # 新增映射（基于 MC百科 数据）
            'another furniture': 'another-furniture',
            '别样家具': 'another-furniture',
            'iceberg': 'iceberg',
            '冰山': 'iceberg',
            '前置': 'iceberg',
            'fabric seasons': 'fabric-seasons',
            'fabric seasons拓展': 'fabric-seasons',
            'jei potion effects': 'jei-potion-effects',
            'jei药水效果': 'jei-potion-effects',
            'rei item manager': 'roughly-enough-items',
            'rei物品管理器': 'roughly-enough-items',
            'roughly enough items': 'roughly-enough-items',
            'waystones': 'waystones',
            '传送石碑': 'waystones',
            'xaeros world map': 'xaeros-world-map',
            'xaeros minimap': 'xaeros-minimap',
            'xaeros世界地图': 'xaeros-world-map',
            'xaeros小地图': 'xaeros-minimap',
            # 新增中文mod映射
            '不死图腾插槽': 'charm-of-undying',
            'charm of undying': 'charm-of-undying',
            'charmofundying': 'charm-of-undying',
            'charm-of-undying': 'charm-of-undying',
            'charm': 'charm-of-undying',
        }
    
    def extract_mod_info(self, filename):
        """从文件名提取 mod 信息"""
        # 移除文件扩展名
        name = filename.replace('.jar', '')
        
        # 常见的版本模式
        version_patterns = [
            r'(\d+\.\d+\.\d+)',  # 1.2.3
            r'(\d+\.\d+)',       # 1.2
            r'(\d+)',            # 1
            r'v(\d+\.\d+\.\d+)', # v1.2.3
            r'v(\d+\.\d+)',      # v1.2
            r'v(\d+)',           # v1
        ]
        
        # 尝试提取版本号
        version = None
        for pattern in version_patterns:
            match = re.search(pattern, name)
            if match:
                version = match.group(1)
                # 从名称中移除版本号
                name = re.sub(pattern, '', name).strip('-_')
                break
        
        # 清理名称
        name = re.sub(r'[【】\[\]\(\)]', '', name)  # 移除中文括号
        name = re.sub(r'[^\w\s-]', '', name)       # 只保留字母数字空格连字符
        name = re.sub(r'\s+', ' ', name).strip()   # 清理多余空格
        
        return {
            'name': name,
            'version': version,
            'filename': filename
        }
    
    def get_search_terms(self, mod_name):
        """获取搜索关键词列表"""
        search_terms = []
        
        # 1. 原始名称
        search_terms.append(mod_name)
        
        # 2. 移除 fabric 相关后缀
        clean_name = re.sub(r'-fabric$', '', mod_name, flags=re.IGNORECASE)
        clean_name = re.sub(r'--fabric$', '', clean_name, flags=re.IGNORECASE)
        clean_name = re.sub(r'__fabric.*$', '', clean_name, flags=re.IGNORECASE)
        if clean_name != mod_name:
            search_terms.append(clean_name)
        
        # 3. 移除版本号
        version_clean = re.sub(r'-\d+\.\d+.*$', '', clean_name)
        if version_clean != clean_name:
            search_terms.append(version_clean)
        
        # 4. 移除 mc 前缀
        mc_clean = re.sub(r'^mcw-', '', clean_name)
        if mc_clean != clean_name:
            search_terms.append(mc_clean)
        
        # 5. 移除特殊字符和多余空格
        clean_special = re.sub(r'[^\w\s-]', '', clean_name)
        clean_special = re.sub(r'\s+', ' ', clean_special).strip()
        if clean_special != clean_name and clean_special:
            search_terms.append(clean_special)
        
        # 6. 常见映射（优先处理）
        for key, value in self.mod_name_mapping.items():
            if key.lower() in mod_name.lower():
                search_terms.append(value)
                # 如果是中文名称，也尝试英文映射
                if any('\u4e00' <= char <= '\u9fff' for char in mod_name):
                    search_terms.append(value)
        
        # 7. 特殊处理
        if 'yungs' in mod_name.lower():
            # YUNG's mods 特殊处理
            if 'nether' in mod_name.lower():
                search_terms.append('yungs-better-nether-fortresses')
            elif 'jungle' in mod_name.lower():
                search_terms.append('yungs-better-jungle-temples')
            elif 'dungeon' in mod_name.lower():
                search_terms.append('yungs-better-dungeons')
            elif 'end' in mod_name.lower():
                search_terms.append('yungs-better-end-island')
            elif 'desert' in mod_name.lower():
                search_terms.append('yungs-better-desert-temples')
            elif 'ocean' in mod_name.lower():
                search_terms.append('yungs-better-ocean-monuments')
        
        # 8. 处理中文名称的特殊情况
        if any('\u4e00' <= char <= '\u9fff' for char in mod_name):
            # 如果是中文名称，尝试提取英文部分
            english_parts = re.findall(r'[a-zA-Z][a-zA-Z0-9_-]*', mod_name)
            for part in english_parts:
                if len(part) > 2:  # 过滤太短的英文部分
                    search_terms.append(part)
        
        # 9. 处理 "前置" 等特殊词汇
        if '前置' in mod_name:
            # 尝试从文件名中提取实际的 mod 名称
            parts = mod_name.split()
            for part in parts:
                if part != '前置' and len(part) > 1:
                    search_terms.append(part)
        
        # 去重并过滤空字符串
        search_terms = list(set([term for term in search_terms if term.strip()]))
        return search_terms
    
    def search_curseforge(self, mod_name, version=None):
        """在 CurseForge 上搜索 mod"""
        if not self.curseforge_api_key:
            logging.warning("未设置 CurseForge API 密钥，跳过 CurseForge 搜索")
            return None
            
        # 获取搜索关键词
        search_terms = self.get_search_terms(mod_name)
        
        for search_term in search_terms:
            try:
                print(f"    尝试 CurseForge 搜索: {search_term}")
                
                # 搜索 mod
                search_url = f"{self.curseforge_base_url}/mods/search"
                params = {
                    "gameId": 432,  # Minecraft
                    "searchFilter": search_term,
                    "sortField": 2,  # Featured
                    "sortOrder": "desc",
                    "pageSize": 20
                }
                
                response = requests.get(search_url, headers=self.curseforge_headers, params=params, timeout=10)
                if response.status_code != 200:
                    logging.warning(f"CurseForge 搜索失败: {response.status_code}")
                    continue
                
                mods = response.json().get('data', [])
                
                for mod in mods:
                    mod_title = mod.get('name', '').lower()
                    mod_slug = mod.get('slug', '').lower()
                    
                    # 改进的匹配逻辑
                    if (search_term.lower() in mod_title or 
                        search_term.lower() in mod_slug or
                        mod_title in search_term.lower()):
                        
                        # 查找 Forge 版本的文件
                        files_url = f"{self.curseforge_base_url}/mods/{mod['id']}/files"
                        files_response = requests.get(files_url, headers=self.curseforge_headers, timeout=10)
                        
                        if files_response.status_code == 200:
                            files = files_response.json().get('data', [])
                            
                            # 优先查找 1.20.1 版本的 Forge mod
                            target_version = "1.20.1"
                            best_match = None
                            
                            for file in files:
                                game_versions = file.get('gameVersions', [])
                                file_name = file.get('fileName', '').lower()
                                
                                # 检查是否为 Forge 版本
                                is_forge = any('forge' in v.lower() for v in game_versions)
                                
                                if is_forge:
                                    # 检查是否包含目标版本
                                    has_target_version = any(target_version in v for v in game_versions)
                                    
                                    if has_target_version:
                                        # 找到完全匹配的版本
                                        return {
                                            'id': mod['id'],
                                            'name': mod['name'],
                                            'file_id': file['id'],
                                            'filename': file['fileName'],
                                            'download_url': file['downloadUrl'],
                                            'version': file.get('displayName', ''),
                                            'search_term': search_term,
                                            'source': 'CurseForge'
                                        }
                                    elif not best_match:
                                        # 保存第一个 Forge 版本作为备选
                                        best_match = {
                                            'id': mod['id'],
                                            'name': mod['name'],
                                            'file_id': file['id'],
                                            'filename': file['fileName'],
                                            'download_url': file['downloadUrl'],
                                            'version': file.get('displayName', ''),
                                            'search_term': search_term,
                                            'source': 'CurseForge'
                                        }
                            
                            # 如果没找到 1.20.1 版本，返回备选版本
                            if best_match:
                                return best_match
                
            except Exception as e:
                logging.error(f"CurseForge 搜索 {search_term} 时出错: {e}")
                continue
        
        return None
    
    def search_modrinth(self, mod_name, version=None):
        """在 Modrinth 上搜索 mod"""
        search_terms = self.get_search_terms(mod_name)
        
        for search_term in search_terms:
            try:
                print(f"    尝试 Modrinth 搜索: {search_term}")
                
                # 搜索 mod
                search_url = f"{self.modrinth_base_url}/search"
                params = {
                    "query": search_term,
                    "facets": json.dumps([["project_type:mod"]]),
                    "limit": 15  # 增加搜索结果数量
                }
                
                response = requests.get(search_url, headers=self.modrinth_headers, params=params, timeout=10)
                if response.status_code != 200:
                    continue
                
                hits = response.json().get('hits', [])
                
                for hit in hits:
                    project_title = hit.get('title', '').lower()
                    project_slug = hit.get('slug', '').lower()
                    project_description = hit.get('description', '').lower()
                    
                    # 改进的匹配逻辑
                    search_lower = search_term.lower()
                    is_match = (
                        search_lower in project_title or 
                        search_lower in project_slug or
                        project_title in search_lower or
                        project_slug in search_lower or
                        # 检查描述中是否包含关键词
                        search_lower in project_description
                    )
                    
                    if is_match:
                        project_id = hit.get('project_id')
                        
                        # 获取项目版本
                        versions_url = f"{self.modrinth_base_url}/project/{project_id}/version"
                        versions_response = requests.get(versions_url, headers=self.modrinth_headers, timeout=10)
                        
                        if versions_response.status_code == 200:
                            versions = versions_response.json()
                            
                            # 优先查找 1.20.1 版本的 Forge mod
                            target_version = "1.20.1"
                            best_match = None
                            
                            for ver in versions:
                                # 检查是否为 Forge 版本
                                loaders = ver.get('loaders', [])
                                game_versions = ver.get('game_versions', [])
                                
                                if 'forge' in loaders:
                                    files = ver.get('files', [])
                                    if files:
                                        # 检查是否包含目标版本
                                        has_target_version = any(target_version in v for v in game_versions)
                                        
                                        if has_target_version:
                                            # 找到完全匹配的版本
                                            return {
                                                'id': project_id,
                                                'name': hit.get('title'),
                                                'version_id': ver['id'],
                                                'filename': files[0]['filename'],
                                                'download_url': files[0]['url'],
                                                'version': ver.get('version_number', ''),
                                                'search_term': search_term,
                                                'source': 'Modrinth'
                                            }
                                        elif not best_match:
                                            # 保存第一个 Forge 版本作为备选
                                            best_match = {
                                                'id': project_id,
                                                'name': hit.get('title'),
                                                'version_id': ver['id'],
                                                'filename': files[0]['filename'],
                                                'download_url': files[0]['url'],
                                                'version': ver.get('version_number', ''),
                                                'search_term': search_term,
                                                'source': 'Modrinth'
                                            }
                            
                            # 如果没找到 1.20.1 版本，返回备选版本
                            if best_match:
                                return best_match
                
            except Exception as e:
                logging.error(f"Modrinth 搜索 {search_term} 时出错: {e}")
                continue
        
        return None
    
    def download_mod(self, mod_info, source):
        """下载 mod 文件"""
        try:
            filename = mod_info['filename']
            download_url = mod_info['download_url']
            
            # 检查是否已下载
            if filename in self.downloaded_mods:
                logging.info(f"跳过已下载的 mod: {filename}")
                return True
            
            # 下载文件
            logging.info(f"正在下载 {source} mod: {filename}")
            response = requests.get(download_url, stream=True, timeout=30)
            
            if response.status_code == 200:
                file_path = self.forge_mods_dir / filename
                
                with open(file_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                
                self.downloaded_mods.add(filename)
                logging.info(f"成功下载: {filename}")
                return True
            else:
                logging.error(f"下载失败 {filename}: {response.status_code}")
                return False
                
        except Exception as e:
            logging.error(f"下载出错 {filename}: {e}")
            return False
    
    def process_fabric_mods(self, platform_choice):
        """处理所有 Fabric mod"""
        if not self.fabric_mods_dir.exists():
            logging.error("fabric_mods 目录不存在")
            return
        
        fabric_mods = list(self.fabric_mods_dir.glob("*.jar"))
        logging.info(f"找到 {len(fabric_mods)} 个 Fabric mod")
        
        success_count = 0
        total_count = len(fabric_mods)
        
        print(f"\n开始处理 {total_count} 个 mod...")
        print("=" * 50)
        
        for i, mod_file in enumerate(fabric_mods, 1):
            mod_info = self.extract_mod_info(mod_file.name)
            print(f"[{i}/{total_count}] 处理: {mod_info['name']}")
            
            found = False
            
            if platform_choice in ['both', 'curseforge']:
                curseforge_result = self.search_curseforge(mod_info['name'], mod_info['version'])
                if curseforge_result:
                    if self.download_mod(curseforge_result, "CurseForge"):
                        success_count += 1
                        found = True
                        print(f"  ✓ 从 CurseForge 下载成功")
            
            if not found and platform_choice in ['both', 'modrinth']:
                modrinth_result = self.search_modrinth(mod_info['name'], mod_info['version'])
                if modrinth_result:
                    if self.download_mod(modrinth_result, "Modrinth"):
                        success_count += 1
                        found = True
                        print(f"  ✓ 从 Modrinth 下载成功 (搜索词: {modrinth_result['search_term']})")
            
            if not found:
                print(f"  ✗ 未找到 Forge 版本")
            
            # 避免请求过于频繁
            time.sleep(0.5)
        
        print("=" * 50)
        print(f"下载完成! 成功下载 {success_count}/{total_count} 个 mod")
        logging.info(f"下载完成! 成功下载 {success_count}/{total_count} 个 mod")
    
    def create_mod_list(self):
        """创建已下载 mod 的列表文件"""
        forge_mods = list(self.forge_mods_dir.glob("*.jar"))
        
        mod_list = []
        for mod_file in forge_mods:
            mod_info = self.extract_mod_info(mod_file.name)
            mod_list.append({
                'filename': mod_file.name,
                'name': mod_info['name'],
                'version': mod_info['version'],
                'size': mod_file.stat().st_size
            })
        
        # 保存为 JSON 文件
        with open('forge_mods_list.json', 'w', encoding='utf-8') as f:
            json.dump(mod_list, f, ensure_ascii=False, indent=2)
        
        # 保存为文本文件
        with open('forge_mods_list.txt', 'w', encoding='utf-8') as f:
            f.write("已下载的 Forge Mod 列表:\n")
            f.write("=" * 50 + "\n\n")
            for mod in mod_list:
                f.write(f"文件名: {mod['filename']}\n")
                f.write(f"名称: {mod['name']}\n")
                f.write(f"版本: {mod['version']}\n")
                f.write(f"大小: {mod['size']} 字节\n")
                f.write("-" * 30 + "\n")
        
        logging.info(f"已创建 mod 列表文件，共 {len(mod_list)} 个 mod")

def set_api_key():
    """设置 CurseForge API 密钥"""
    print("\n=== CurseForge API 密钥设置 ===")
    print("1. 访问 https://console.curseforge.com/")
    print("2. 注册/登录账号")
    print("3. 创建 API 密钥")
    print("4. 复制密钥")
    print()
    
    api_key = input("请输入您的 CurseForge API 密钥 (直接回车跳过): ").strip()
    
    if api_key:
        # 设置环境变量
        os.environ["CURSEFORGE_API_KEY"] = api_key
        print("✓ API 密钥设置成功!")
        return True
    else:
        print("跳过 API 密钥设置")
        return False

def get_platform_choice():
    """获取用户选择的平台"""
    print("\n请选择下载平台:")
    print("1. 仅从 Modrinth 下载 (推荐，无需 API 密钥)")
    print("2. 仅从 CurseForge 下载 (需要 API 密钥)")
    print("3. 从两个平台下载 (优先 CurseForge)")
    print("4. 设置 CurseForge API 密钥")
    print("5. 退出")
    
    while True:
        choice = input("\n请输入选择 (1-5): ").strip()
        if choice == '1':
            return 'modrinth'
        elif choice == '2':
            return 'curseforge'
        elif choice == '3':
            return 'both'
        elif choice == '4':
            set_api_key()
            return get_platform_choice()  # 重新选择
        elif choice == '5':
            return 'exit'
        else:
            print("无效选择，请输入 1-5")

def main():
    print("Fabric Mod Forge 版本下载器 - 最终优化版")
    print("=" * 50)
    print("整合所有功能：平台选择、API设置、智能搜索")
    print()
    
    # 检查 CurseForge API 密钥
    if not os.getenv("CURSEFORGE_API_KEY"):
        print("注意: 未设置 CURSEFORGE_API_KEY 环境变量")
        print("如需使用 CurseForge，请选择选项 4 进行设置")
        print()
    
    # 获取用户选择
    platform_choice = get_platform_choice()
    if platform_choice == 'exit':
        print("退出程序")
        return
    
    downloader = ModDownloader()
    
    try:
        # 处理 Fabric mods
        downloader.process_fabric_mods(platform_choice)
        
        # 创建 mod 列表
        downloader.create_mod_list()
        
        print("\n下载完成! 请查看 forge_mods 目录和日志文件。")
        
    except KeyboardInterrupt:
        print("\n用户中断操作")
    except Exception as e:
        logging.error(f"程序执行出错: {e}")
        print(f"程序执行出错: {e}")

if __name__ == "__main__":
    main()