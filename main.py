import discord
from discord import app_commands
from discord.ext import tasks, commands
from discord.ui import Button, View
import os
import io
import time
from config.discord_token import TOKEN
import math
import aiohttp
import asyncio
import json
import html
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any

from core.monitor import AccountMonitor

# --- CONFIGURAÇÃO DO BOT DISCORD ---
intents = discord.Intents.default()
intents.message_content = False
intents.guilds = True
bot = discord.Client(intents=intents)
tree = app_commands.CommandTree(bot)

# --- VARIÁVEIS GLOBAIS DE MONITORAMENTO ---
MAX_ACCOUNTS = 3
account_monitors: Dict[str, AccountMonitor] = {}
monitoring_channel_id: Optional[int] = None
accounts_file = Path("data/accounts_data.json")


def load_accounts() -> Dict[str, str]:
    """--- CARREGA CONTAS SALVAS DO ARQUIVO ---"""
    if accounts_file.exists():
        try:
            with open(accounts_file, 'r') as f:
                data = json.load(f)
                return data.get('accounts', {})
        except:
            pass
    return {}


def save_accounts(accounts: Dict[str, str]):
    """--- SALVA CONTAS NO ARQUIVO DE PERSISTÊNCIA ---"""
    try:
        data = {
            'accounts': accounts,
            'channel_id': monitoring_channel_id
        }
        with open(accounts_file, 'w') as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Erro ao salvar contas: {e}")


def load_channel_id() -> Optional[int]:
    """--- CARREGA ID DO CANAL DE MONITORAMENTO ---"""
    if accounts_file.exists():
        try:
            with open(accounts_file, 'r') as f:
                data = json.load(f)
                return data.get('channel_id')
        except:
            pass
    return None


@bot.event
async def on_ready():
    """--- BOT INICIADO E PRONTO ---"""
    await tree.sync()
    print(f'✅ Bot conectado como {bot.user}')
    print(f'🔗 ID: {bot.user.id}')
    
    global monitoring_channel_id
    monitoring_channel_id = load_channel_id()
    accounts = load_accounts()
    
    if accounts:
        print(f"🔄 {len(accounts)} conta(s) encontrada(s), inicializando monitoramento...")
        for account_name, cookie in accounts.items():
            try:
                monitor = AccountMonitor(cookie, check_interval=60)
                await monitor.initialize()
                account_monitors[account_name] = monitor
                print(f"✅ Conta '{account_name}' inicializada!")
            except Exception as e:
                print(f"❌ Erro ao inicializar conta '{account_name}': {e}")
        
        if account_monitors and not monitor_loop.is_running():
            monitor_loop.start()
            print("✅ Loop de monitoramento iniciado!")
    else:
        print("⚠️ Nenhuma conta configurada. Use /setup para adicionar contas.")


@tasks.loop(seconds=60)
async def monitor_loop():
    """--- LOOP CONTÍNUO DE MONITORAMENTO PARA TODAS AS CONTAS ---"""
    global monitoring_channel_id
    
    if not account_monitors or not monitoring_channel_id:
        return
    
    for account_name, monitor in account_monitors.items():
        try:
            changes = await monitor.check_changes()
            
            if changes:
                channel = bot.get_channel(monitoring_channel_id)
                if channel:
                    await send_change_notification(channel, changes, account_name)
        
        except Exception as e:
            print(f"❌ Erro no monitoramento da conta '{account_name}': {e}")
        
        await asyncio.sleep(2)


async def send_change_notification(channel, changes: Dict[str, Any], account_name: str, monitor=None):
    """--- ENVIA NOTIFICAÇÃO DE MUDANÇAS DETECTADAS NO DISCORD ---"""
    embed = discord.Embed(
        title=f"🔔 Mudanças Detectadas - {account_name}",
        color=discord.Color.orange(),
        timestamp=datetime.now()
    )
    
    change_details = changes.get('changes', {})
    
    # --- MUDANÇA DE NOME ---
    if 'username' in change_details:
        old_name = change_details['username']['old']
        new_name = change_details['username']['new']
        embed.add_field(
            name="👤 Nome de Usuário",
            value=f"`{old_name}` → `{new_name}`",
            inline=False
        )
    
    # --- MUDANÇA DE DISPLAY NAME ---
    if 'display_name' in change_details:
        old_display = change_details['display_name']['old']
        new_display = change_details['display_name']['new']
        embed.add_field(
            name="✨ Nome de Exibição",
            value=f"`{old_display}` → `{new_display}`",
            inline=False
        )
    
    # --- FOTO DE PERFIL ATUAL ---
    avatar_url = None
    if 'avatar' in change_details:
        embed.add_field(
            name="🖼️ Foto de Perfil",
            value="A foto de perfil foi alterada!",
            inline=False
        )
        avatar_url = change_details['avatar']['new']
    if not avatar_url:
        monitor_ref = account_monitors.get(account_name)
        if monitor_ref is not None:
            state = monitor_ref.get_current_state() if hasattr(monitor_ref, 'get_current_state') else None
            if state and state.get('avatar_url'):
                avatar_url = state['avatar_url']
    if avatar_url:
        embed.set_thumbnail(url=avatar_url)
    
    # --- MUDANÇA DE ROBUX ---
    if 'robux' in change_details:
        robux_data = change_details['robux']
        old_robux = robux_data['old']
        new_robux = robux_data['new']
        difference = robux_data['difference']
        initial_robux = robux_data.get('initial', old_robux)

        if difference > 0:
            emoji = "💰"
            action = "Ganhou"
            color_text = "🟢"
        else:
            emoji = "💸"
            action = "Gastou"
            color_text = "🔴"

        robux_text = f"{emoji} **{action} {abs(difference):,} Robux**\n"
        robux_text += f"Saldo Anterior: `{old_robux:,}` R$\n"
        robux_text += f"Saldo Atual: `{new_robux:,}` R$\n"
        robux_text += f"Saldo Inicial: `{initial_robux:,}` R$"

        embed.add_field(
            name=f"{color_text} Mudança de Robux",
            value=robux_text,
            inline=False
        )

        # --- COMPRAS RECENTES (ÚLTIMAS 3) ---
        recent_purchases = robux_data.get('recent_purchases')
        if recent_purchases and len(recent_purchases) > 0:
            for i, purchase in enumerate(recent_purchases[:3], 1):
                item_name = purchase.get('item_name', 'Item Desconhecido')
                amount = abs(purchase.get('amount', 0))
                date = purchase.get('date', '')
                field_value = f"Valor: `{amount}` R$\nData: `{date}`"
                embed.add_field(
                    name=f"🛍️ Última Compra #{i}: {item_name}",
                    value=field_value,
                    inline=False
                )
    
    embed.set_footer(text="Monitor Roblox")
    await channel.send(embed=embed)


@tree.command(name="setup", description="Adiciona uma conta Roblox para monitorar")
@app_commands.describe(
    nome_conta="Nome para identificar a conta (ex: Principal, Alt1, Alt2)",
    cookie="Cookie .ROBLOSECURITY da conta Roblox"
)
async def setup_command(interaction: discord.Interaction, nome_conta: str, cookie: str):
    """--- CONFIGURA MONITORAMENTO COM COOKIE ROBLOX ---"""
    await interaction.response.defer(ephemeral=True)
    
    try:
        # --- VERIFICA LIMITE DE CONTAS ---
        if len(account_monitors) >= MAX_ACCOUNTS and nome_conta not in account_monitors:
            await interaction.followup.send(
                f"❌ Limite de {MAX_ACCOUNTS} contas atingido! Use `/remove` para remover uma conta antes de adicionar outra.",
                ephemeral=True
            )
            return
        
        # --- INICIALIZA MONITOR ---
        global monitoring_channel_id
        monitor = AccountMonitor(cookie, check_interval=60)
        initial_state = await monitor.initialize()
        
        # --- SALVA MONITOR E CANAL ---
        account_monitors[nome_conta] = monitor
        monitoring_channel_id = interaction.channel_id
        
        # --- PERSISTE DADOS ---
        accounts = load_accounts()
        accounts[nome_conta] = cookie
        save_accounts(accounts)
        
        # --- INICIA LOOP SE NÃO ESTIVER RODANDO ---
        if not monitor_loop.is_running():
            monitor_loop.start()
        
        # --- CRIA EMBED COM INFORMAÇÕES INICIAIS ---
        embed = discord.Embed(
            title="✅ Conta Adicionada ao Monitoramento!",
            description=f"A conta **{nome_conta}** agora está sendo monitorada.",
            color=discord.Color.green()
        )
        
        embed.add_field(name="🏷️ Nome", value=nome_conta, inline=True)
        embed.add_field(name="👤 Usuário", value=initial_state['username'], inline=True)
        embed.add_field(name="🆔 User ID", value=str(initial_state['user_id']), inline=True)
        embed.add_field(name="💰 Saldo Inicial", value=f"{initial_state['robux_balance']:,} R$", inline=True)
        
        if initial_state['avatar_url']:
            embed.set_thumbnail(url=initial_state['avatar_url'])
        
        embed.add_field(
            name="📊 Canal de Notificações",
            value=f"<#{interaction.channel_id}>",
            inline=False
        )
        
        embed.set_footer(text="As mudanças serão notificadas neste canal")
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except Exception as e:
        await interaction.followup.send(
            f"❌ Erro ao configurar monitoramento: {str(e)}",
            ephemeral=True
        )


@tree.command(name="status", description="Mostra o status de todas as contas ou de uma específica")
@app_commands.describe(nome_conta="Nome da conta (opcional - mostra todas se não especificar)")
async def status_command(interaction: discord.Interaction, nome_conta: Optional[str] = None):
    """--- MOSTRA STATUS ATUAL DAS CONTAS ---"""
    await interaction.response.defer()
    
    if not account_monitors:
        await interaction.followup.send("❌ Nenhuma conta está sendo monitorada. Use `/setup` para adicionar contas.")
        return
    
    # --- EXIBE STATUS DE UMA CONTA ESPECÍFICA ---
    if nome_conta:
        if nome_conta not in account_monitors:
            await interaction.followup.send(f"❌ Conta '{nome_conta}' não encontrada. Use `/lista` para ver todas as contas.")
            return
        
        monitor = account_monitors[nome_conta]
        current_state = monitor.get_current_state()
        initial_state = monitor.get_initial_state()
        
        if not current_state:
            await interaction.followup.send(f"❌ Erro ao obter status da conta '{nome_conta}'.")
            return
        
        embed = discord.Embed(
            title=f"📊 Status - {nome_conta}",
            color=discord.Color.blue(),
            timestamp=datetime.now()
        )
        
        # --- INFORMAÇÕES BÁSICAS ---
        embed.add_field(name="👤 Usuário", value=current_state['username'], inline=True)
        embed.add_field(name="🆔 ID", value=str(current_state['user_id']), inline=True)
        embed.add_field(name="✨ Nome de Exibição", value=current_state['display_name'] or "N/A", inline=True)
        
        # --- CÁLCULO DE SALDO ---
        current_robux = current_state['robux_balance']
        initial_robux = initial_state['robux_balance'] if initial_state else current_robux
        total_spent = initial_robux - current_robux
        
        robux_info = f"💰 Saldo Atual: `{current_robux:,}` R$\n"
        robux_info += f"📊 Saldo Inicial: `{initial_robux:,}` R$\n"
        
        if total_spent != 0:
            if total_spent > 0:
                robux_info += f"💸 Total Gasto: `{total_spent:,}` R$"
            else:
                robux_info += f"💰 Total Ganho: `{abs(total_spent):,}` R$"
        
        embed.add_field(name="💵 Robux", value=robux_info, inline=False)
        
        # --- ADICIONA AVATAR ---
        if current_state['avatar_url']:
            embed.set_thumbnail(url=current_state['avatar_url'])
        
        # --- DATA DE CRIAÇÃO DA CONTA ---
        if current_state.get('created'):
            created_date = current_state['created'].split('T')[0]
            embed.add_field(name="📅 Conta Criada", value=created_date, inline=True)
        
        embed.set_footer(text="Monitor Roblox")
        await interaction.followup.send(embed=embed)
    
    # --- EXIBE STATUS DE TODAS AS CONTAS ---
    else:
        embed = discord.Embed(
            title=f"📊 Status de Todas as Contas ({len(account_monitors)})",
            color=discord.Color.blue(),
            timestamp=datetime.now()
        )
        
        for acc_name, monitor in account_monitors.items():
            current_state = monitor.get_current_state()
            initial_state = monitor.get_initial_state()
            if current_state:
                current_robux = current_state['robux_balance']
                initial_robux = initial_state['robux_balance'] if initial_state else current_robux
                total_spent = initial_robux - current_robux
                info = f"**👤 Usuário:** {current_state['username']}\n"
                info += f"**💰 Saldo:** `{current_robux:,}` R$\n"
                info += f"**📊 Inicial:** `{initial_robux:,}` R$\n"
                if total_spent > 0:
                    info += f"**💸 Gasto:** `{total_spent:,}` R$"
                elif total_spent < 0:
                    info += f"**💰 Ganho:** `{abs(total_spent):,}` R$"
                embed.add_field(name=f"🏷️ {acc_name}", value=info, inline=True)
        embed.set_footer(text="Use /status <nome> para ver detalhes de uma conta")
        await interaction.followup.send(embed=embed)


@tree.command(name="reset", description="Reseta o saldo inicial de uma conta")
@app_commands.describe(nome_conta="Nome da conta para resetar")
async def reset_command(interaction: discord.Interaction, nome_conta: str):
    """--- RESETA O SALDO INICIAL DE UMA CONTA ---"""
    await interaction.response.defer(ephemeral=True)
    
    if nome_conta not in account_monitors:
        await interaction.followup.send(f"❌ Conta '{nome_conta}' não encontrada.", ephemeral=True)
        return
    
    monitor = account_monitors[nome_conta]
    monitor.reset_initial_state()
    current_state = monitor.get_current_state()
    
    embed = discord.Embed(
        title=f"🔄 Saldo Resetado - {nome_conta}",
        description="O saldo inicial foi atualizado para o saldo atual.",
        color=discord.Color.green()
    )
    
    if current_state:
        embed.add_field(
            name="💰 Novo Saldo Inicial",
            value=f"`{current_state['robux_balance']:,}` R$",
            inline=False
        )
    
    await interaction.followup.send(embed=embed, ephemeral=True)


@tree.command(name="remove", description="Remove uma conta do monitoramento")
@app_commands.describe(nome_conta="Nome da conta para remover")
async def remove_command(interaction: discord.Interaction, nome_conta: str):
    """--- REMOVE UMA CONTA DO MONITORAMENTO ---"""
    await interaction.response.defer(ephemeral=True)
    
    if nome_conta not in account_monitors:
        await interaction.followup.send(f"❌ Conta '{nome_conta}' não encontrada.", ephemeral=True)
        return
    
    # --- REMOVE CONTA DO DICIONÁRIO ---
    del account_monitors[nome_conta]
    
    # --- REMOVE DO ARQUIVO DE PERSISTÊNCIA ---
    accounts = load_accounts()
    if nome_conta in accounts:
        del accounts[nome_conta]
        save_accounts(accounts)
    
    # --- PARA O LOOP SE NÃO HOUVER MAIS CONTAS ---
    if not account_monitors and monitor_loop.is_running():
        monitor_loop.stop()
    
    await interaction.followup.send(f"✅ Conta '{nome_conta}' removida do monitoramento.", ephemeral=True)


@tree.command(name="lista", description="Lista todas as contas sendo monitoradas")
async def lista_command(interaction: discord.Interaction):
    """--- LISTA TODAS AS CONTAS SENDO MONITORADAS ---"""
    await interaction.response.defer()
    
    if not account_monitors:
        await interaction.followup.send("📭 Nenhuma conta está sendo monitorada no momento.\nUse `/setup` para adicionar contas.")
        return
    
    embed = discord.Embed(
        title=f"📋 Contas Monitoradas ({len(account_monitors)}/{MAX_ACCOUNTS})",
        description="Lista de todas as contas ativas no monitoramento:",
        color=discord.Color.blue()
    )
    
    for i, (nome, monitor) in enumerate(account_monitors.items(), 1):
        state = monitor.get_current_state()
        if state:
            info = f"**👤 Usuário:** {state['username']}\n"
            info += f"**💰 Saldo:** `{state['robux_balance']:,}` R$\n"
            info += f"**🆔 ID:** `{state['user_id']}`"
            embed.add_field(name=f"{i}. {nome}", value=info, inline=True)
    
    embed.set_footer(text=f"Use /status <nome> para ver detalhes • Limite: {MAX_ACCOUNTS} contas")
    await interaction.followup.send(embed=embed)


@tree.command(name="stop", description="Para o monitoramento de TODAS as contas")
async def stop_command(interaction: discord.Interaction):
    """--- PARA O MONITORAMENTO DE TODAS AS CONTAS ---"""
    await interaction.response.defer(ephemeral=True)
    
    if not account_monitors:
        await interaction.followup.send("❌ Nenhuma conta está sendo monitorada.", ephemeral=True)
        return
    
    count = len(account_monitors)
    
    # --- PARA O LOOP DE MONITORAMENTO ---
    if monitor_loop.is_running():
        monitor_loop.stop()
    
    # --- LIMPA TODOS OS MONITORS ---
    account_monitors.clear()
    
    # --- REMOVE ARQUIVO DE CONTAS ---
    if accounts_file.exists():
        accounts_file.unlink()
    
    await interaction.followup.send(
        f"⏹️ Monitoramento parado! {count} conta(s) removida(s).",
        ephemeral=True
    )


# --- INICIA O BOT DISCORD ---
if __name__ == "__main__":
    print("🤖 Iniciando Roblox Monitor Bot...")
    bot.run(TOKEN)