"""
--- GERENCIA O MONITORAMENTO CONTÍNUO DE UMA CONTA ROBLOX ---
"""
import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, List, Any
from .roblox_api import RobloxAccountMonitor


class AccountMonitor:
    """--- GERENCIA O MONITORAMENTO CONTÍNUO DA CONTA ---"""
    
    def __init__(self, cookie: str, check_interval: int = 60):
        self.cookie = cookie
        self.check_interval = check_interval
        self.state_file = Path("data/account_state.json")
        self.last_state: Optional[Dict[str, Any]] = None
        self.initial_state: Optional[Dict[str, Any]] = None
        self.is_monitoring = False
        self.load_state()
    
    def load_state(self):
        """--- CARREGA ÚLTIMO ESTADO SALVO ---"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.last_state = data.get('last_state')
                    self.initial_state = data.get('initial_state')
                print("✅ Estado anterior carregado")
            except Exception as e:
                print(f"⚠️ Erro ao carregar estado: {e}")
    
    def save_state(self):
        """--- SALVA ESTADO ATUAL ---"""
        try:
            data = {
                'last_state': self.last_state,
                'initial_state': self.initial_state,
                'last_update': datetime.now().isoformat()
            }
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️ Erro ao salvar estado: {e}")
    
    async def initialize(self) -> Dict[str, Any]:
        """--- INICIALIZA MONITORAMENTO E OBTÉM ESTADO INICIAL ---"""
        async with RobloxAccountMonitor(self.cookie) as api:
            account_data = await api.get_full_account_data()
            self.initial_state = account_data.copy()
            self.last_state = account_data
            self.save_state()
            return account_data
    
    async def check_changes(self) -> Optional[Dict[str, Any]]:
        """--- VERIFICA MUDANÇAS NA CONTA E RETORNA AS DIFERENÇAS ---"""
        if not self.last_state:
            return None
        
        async with RobloxAccountMonitor(self.cookie) as api:
            current_state = await api.get_full_account_data()
            
            changes = {
                'has_changes': False,
                'timestamp': datetime.now().isoformat(),
                'changes': {}
            }
            
            # --- VERIFICA MUDANÇA DE NOME DE USUÁRIO ---
            if current_state['username'] != self.last_state['username']:
                changes['has_changes'] = True
                changes['changes']['username'] = {
                    'old': self.last_state['username'],
                    'new': current_state['username']
                }
            
            # --- VERIFICA MUDANÇA DE AVATAR ---
            if current_state['avatar_url'] != self.last_state['avatar_url']:
                changes['has_changes'] = True
                changes['changes']['avatar'] = {
                    'old': self.last_state['avatar_url'],
                    'new': current_state['avatar_url']
                }
            
            # --- VERIFICA MUDANÇA DE SALDO ROBUX ---
            old_robux = self.last_state['robux_balance']
            new_robux = current_state['robux_balance']
            
            if old_robux != new_robux:
                changes['has_changes'] = True
                difference = new_robux - old_robux
                
                changes['changes']['robux'] = {
                    'old': old_robux,
                    'new': new_robux,
                    'difference': difference,
                    'initial': self.initial_state['robux_balance'] if self.initial_state else old_robux
                }
                
                # --- OBTÉM COMPRAS RECENTES SE SALDO DIMINUIU ---
                if difference < 0:
                    recent_purchases = await api.get_recent_purchases(5)
                    if recent_purchases:
                        changes['changes']['robux']['recent_purchases'] = recent_purchases
            
            # --- VERIFICA MUDANÇA DE DISPLAY NAME ---
            if current_state['display_name'] != self.last_state['display_name']:
                changes['has_changes'] = True
                changes['changes']['display_name'] = {
                    'old': self.last_state['display_name'],
                    'new': current_state['display_name']
                }
            
            # --- ATUALIZA ÚLTIMO ESTADO E PERSISTE ---
            self.last_state = current_state
            self.save_state()
            
            return changes if changes['has_changes'] else None
    
    def get_current_state(self) -> Optional[Dict[str, Any]]:
        """--- RETORNA ESTADO ATUAL ---"""
        return self.last_state
    
    def get_initial_state(self) -> Optional[Dict[str, Any]]:
        """--- RETORNA ESTADO INICIAL ---"""
        return self.initial_state
    
    def reset_initial_state(self):
        """--- RESETA O ESTADO INICIAL PARA O ESTADO ATUAL ---"""
        if self.last_state:
            self.initial_state = self.last_state.copy()
            self.save_state()
