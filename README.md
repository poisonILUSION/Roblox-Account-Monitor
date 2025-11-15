# 🎮 Roblox Monitor Bot

Um bot Discord para monitorar mudanças em contas Roblox em tempo real, incluindo saldo de Robux, nome de usuário, foto de perfil e compras recentes.

## ✨ Funcionalidades

- 📊 **Monitoramento Contínuo** - Verifica mudanças a cada 60 segundos
- 💰 **Rastreamento de Robux** - Notificações automáticas sobre ganhos/gastos
- 👤 **Mudanças de Perfil** - Detecta alterações de nome de usuário e display name
- 🖼️ **Foto de Perfil** - Acompanha mudanças de avatar
- 📋 **Múltiplas Contas** - Suporta até 3 contas simultâneas
- 💾 **Persistência** - Salva dados automaticamente

## 🚀 Instalação

### Pré-requisitos
- Python 3.10+
- Discord.py 2.3+
- aiohttp 3.8+

### Setup

1. **Clone o repositório**
```bash
git clone https://github.com/Panda28007/botdiscord.git
cd BOTMonitor
```

2. **Instale as dependências**
```bash
pip install -r requirements.txt
```

3. **Configure o token**
- Crie um arquivo `config/discord_token.py`
- Adicione seu token do Discord:
```python
TOKEN = "seu_token_aqui"
```

4. **Execute o bot**
```bash
python main.py
```

## 📋 Comandos

| Comando | Descrição | Uso |
|---------|-----------|-----|
| `/setup` | Adiciona uma conta Roblox | `/setup nome_conta cookie` |
| `/status` | Mostra status das contas | `/status [nome_conta]` |
| `/lista` | Lista todas as contas | `/lista` |
| `/reset` | Reseta saldo inicial | `/reset nome_conta` |
| `/remove` | Remove uma conta | `/remove nome_conta` |
| `/stop` | Para o monitoramento | `/stop` |

## 🔒 Segurança

⚠️ **Importante**: Este projeto ignora arquivos sensíveis automaticamente:
- `config/discord_token.py` - Token do Discord
- `data/` - Cookies e dados de contas
- Arquivos `.env`

**Nunca** commit credenciais no repositório!

## 📁 Estrutura

```
BOTMonitor/
├── main.py              # Bot principal
├── config/
│   └── discord_token.py # Token (⚠️ não versionado)
├── core/
│   ├── monitor.py       # Lógica de monitoramento
│   └── roblox_api.py    # Integração com API Roblox
├── data/
│   └── *.json          # Dados persistidos (⚠️ não versionado)
└── requirements.txt     # Dependências
```

## 🔗 Obtendo Cookie Roblox

1. Acesse [Roblox.com](https://www.roblox.com)
2. Faça login na sua conta
3. Abra o DevTools (F12)
4. Vá em `Application` → `Cookies` → `roblox.com`
5. Procure por `.ROBLOSECURITY` e copie o valor

## ⚙️ Configuração

Máximo de contas: **3** (edite `MAX_ACCOUNTS` em `main.py`)

Intervalo de verificação: **60 segundos** (edite em `monitor_loop`)

## 🐛 Troubleshooting

**Bot não conecta**
- Verifique o token em `config/discord_token.py`
- Confirme permissões no servidor Discord

**Erro ao adicionar conta**
- Verifique se o cookie é válido
- Cookie pode ter expirado (obtenha um novo)

## 📄 Licença

MIT License - Sinta-se livre para usar e modificar!

## 👨‍💻 Autor

**Panda28007** - [GitHub](https://github.com/Panda28007)

---

**💡 Sugestões e bugs?** Abra uma issue no repositório!
