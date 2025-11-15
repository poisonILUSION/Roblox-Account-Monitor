"""
--- API CLIENT PARA MONITORAR CONTA ROBLOX ---
"""
import aiohttp
import asyncio
import json
from typing import Optional, Dict, Any, List
from datetime import datetime


class RobloxAccountMonitor:
    """--- CLIENTE PARA MONITORAR CONTA ROBLOX USANDO COOKIE ---"""
    
    def __init__(self, cookie: str):
        self.cookie = cookie
        self.session: Optional[aiohttp.ClientSession] = None
        self.user_id: Optional[int] = None
        self.csrf_token: Optional[str] = None
        
    async def __aenter__(self):
        """--- INICIALIZA SESSÃO HTTP ---"""
        headers = {
            'Cookie': f'.ROBLOSECURITY={self.cookie}',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
        }
        self.session = aiohttp.ClientSession(headers=headers)
        await self._get_csrf_token()
        await self._get_user_id()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """--- FECHA SESSÃO HTTP ---"""
        if self.session:
            await self.session.close()
    
    async def _get_csrf_token(self):
        """--- OBTÉM CSRF TOKEN NECESSÁRIO PARA REQUISIÇÕES ---"""
        try:
            async with self.session.post('https://auth.roblox.com/v2/logout') as response:
                self.csrf_token = response.headers.get('x-csrf-token')
                if self.csrf_token:
                    self.session.headers.update({'x-csrf-token': self.csrf_token})
        except Exception as e:
            print(f"Erro ao obter CSRF token: {e}")
    
    async def _get_user_id(self):
        """--- OBTÉM ID DO USUÁRIO AUTENTICADO ---"""
        try:
            async with self.session.get('https://users.roblox.com/v1/users/authenticated') as response:
                if response.status == 200:
                    data = await response.json()
                    self.user_id = data.get('id')
        except Exception as e:
            print(f"Erro ao obter user ID: {e}")
    
    async def get_user_info(self) -> Optional[Dict[str, Any]]:
        """--- OBTÉM INFORMAÇÕES DO USUÁRIO (NOME, DESCRIÇÃO, ETC) ---"""
        if not self.user_id:
            return None
        
        try:
            async with self.session.get(f'https://users.roblox.com/v1/users/{self.user_id}') as response:
                if response.status == 200:
                    return await response.json()
        except Exception as e:
            print(f"Erro ao obter informações do usuário: {e}")
        return None
    
    async def get_avatar_headshot(self, size: str = "150x150") -> Optional[str]:
        """--- OBTÉM URL DA FOTO DE PERFIL DO USUÁRIO ---"""
        if not self.user_id:
            return None
        
        try:
            url = f'https://thumbnails.roblox.com/v1/users/avatar-headshot?userIds={self.user_id}&size={size}&format=Png&isCircular=false'
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('data') and len(data['data']) > 0:
                        return data['data'][0].get('imageUrl')
        except Exception as e:
            print(f"Erro ao obter avatar: {e}")
        return None
    
    async def get_robux_balance(self) -> Optional[int]:
        """--- OBTÉM SALDO DE ROBUX DA CONTA ---"""
        if not self.user_id:
            return None
        
        try:
            async with self.session.get(f'https://economy.roblox.com/v1/users/{self.user_id}/currency') as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('robux', 0)
        except Exception as e:
            print(f"Erro ao obter saldo: {e}")
        return None
    
    async def get_transaction_history(self, limit: int = 100) -> Optional[List[Dict[str, Any]]]:
        """--- OBTÉM HISTÓRICO DE TRANSAÇÕES DETALHADO ---"""
        if not self.user_id:
            return None
        
        transactions = []
        
        try:
            # --- TIPOS DE TRANSAÇÕES DISPONÍVEIS NA API ---
            transaction_types = ['Purchase', 'Sale', 'AffiliateSale', 'DevEx', 'GroupPayout', 'AdSpend']
            
            for trans_type in transaction_types:
                url = f'https://economy.roblox.com/v2/users/{self.user_id}/transactions?transactionType={trans_type}&limit={limit}'
                try:
                    async with self.session.get(url) as response:
                        if response.status == 200:
                            data = await response.json()
                            if data.get('data'):
                                print(f"✅ [API] {trans_type}: {len(data['data'])} transações encontradas")
                                for item in data['data']:
                                    transactions.append(item)
                        else:
                            print(f"⚠️ [API] {trans_type} retornou status {response.status}")
                except Exception as e:
                    print(f"❌ [API] Erro ao buscar {trans_type}: {e}")
            
            # --- ORDENA TRANSAÇÕES POR DATA (MAIS RECENTE PRIMEIRO) ---
            transactions.sort(key=lambda x: x.get('created', ''), reverse=True)
            print(f"📊 [API] Total de transações encontradas: {len(transactions)}")
            return transactions
            
        except Exception as e:
            print(f"❌ [API] Erro geral ao obter transações: {e}")
        return None
    
    async def get_recent_purchases(self, limit: int = 10) -> Optional[List[Dict[str, Any]]]:
        """--- OBTÉM COMPRAS RECENTES COM DETALHES FORMATADOS ---"""
        print(f"🔍 [API] Buscando compras recentes (limite: {limit})...")
        transactions = await self.get_transaction_history(limit * 5)  # Busca mais para filtrar
        
        if not transactions:
            print("⚠️ [API] Nenhuma transação encontrada")
            return None
        
        purchases = []
        for trans in transactions:
            # --- EXTRAI VALOR DA TRANSAÇÃO ---
            currency_amount = 0
            
            # --- TENTA OBTER VALOR DE DIFERENTES MANEIRAS ---
            if 'currency' in trans and 'amount' in trans['currency']:
                currency_amount = trans['currency']['amount']
            elif 'robuxAmount' in trans:
                currency_amount = trans['robuxAmount']
            elif 'amount' in trans:
                currency_amount = trans['amount']
            
            if currency_amount < 0:
                # --- EXTRAI INFORMAÇÕES DA TRANSAÇÃO ---
                created = trans.get('created', '')
                details = trans.get('details', {})
                
                # --- FORMATA A DATA ---
                try:
                    dt = datetime.fromisoformat(created.replace('Z', '+00:00'))
                    data_formatada = dt.strftime('%d/%m/%y %H:%M')
                except:
                    data_formatada = created
                
                # --- OBTÉM NOME DO ITEM ---
                item_name = (
                    details.get('name') or 
                    trans.get('itemName') or 
                    trans.get('description') or
                    'Item Desconhecido'
                )
                
                item_type = details.get('type', 'Unknown')
                
                # --- OBTÉM INFORMAÇÕES DO LOCAL ---
                place_name = ''
                if 'place' in details and details['place']:
                    place_name = details['place'].get('name', '')
                
                if not place_name:
                    place_name = details.get('name', '') or trans.get('agent', {}).get('name', 'Desconhecido')
                
                purchase = {
                    'date': data_formatada,
                    'source': place_name[:30],
                    'description': f"Comprado {abs(currency_amount)}\n{item_name[:30]}",
                    'amount': currency_amount,
                    'item_name': item_name,
                    'item_type': item_type,
                    'robux_spent': abs(currency_amount)
                }
                purchases.append(purchase)
                
                if len(purchases) >= limit:
                    break
        
        return purchases if purchases else None
    
    async def get_full_account_data(self) -> Dict[str, Any]:
        """--- OBTÉM TODOS OS DADOS DA CONTA DE UMA VEZ ---"""
        user_info = await self.get_user_info()
        avatar_url = await self.get_avatar_headshot()
        robux = await self.get_robux_balance()
        
        return {
            'user_id': self.user_id,
            'username': user_info.get('name', 'Unknown') if user_info else 'Unknown',
            'display_name': user_info.get('displayName', '') if user_info else '',
            'description': user_info.get('description', '') if user_info else '',
            'created': user_info.get('created', '') if user_info else '',
            'avatar_url': avatar_url,
            'robux_balance': robux if robux is not None else 0,
            'timestamp': datetime.now().isoformat()
        }
