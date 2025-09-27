import discord
from discord.ext import commands
import random
import aiohttp
import asyncio
import yt_dlp
import json
import os
import time
from datetime import datetime, timedelta

# ===================== CONFIGURAÇÕES =====================
TOKEN = "SEU_TOKEN_AQUI"
LOG_CHANNEL_ID = 1234567890
TICKET_CATEGORY_ID = 1234567890

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

# ===================== SISTEMA DE XP =====================
XP_FILE = "xp.json"
def load_xp():
    if not os.path.exists(XP_FILE):
        return {}
    with open(XP_FILE, "r") as f:
        return json.load(f)

def save_xp(data):
    with open(XP_FILE, "w") as f:
        json.dump(data, f, indent=2)

cooldowns = {}

# ===================== AUTO-MOD E XP =====================
@bot.event
async def on_message(message):
    if message.author.bot or not message.guild:
        return

    # ====== AUTO-MOD ======
    bad_words = {"porra", "tmnc", "fdp", "caralho"}  
    for w in bad_words:
        if w in message.content.lower():
            await message.delete()
            await warn_system(message.author, message.guild, f"Uso de linguagem inadequada ({w})", auto=True)
            return

    # Flood check
    if len(message.content) > 400:  
        await message.delete()
        await warn_system(message.author, message.guild, "Flood detectado (mensagem muito longa)", auto=True)
        return

    # Spam check
    if message.content.lower().count("http") > 3:  
        await message.delete()
        await warn_system(message.author, message.guild, "Spam de links detectado", auto=True)
        return

    # ====== SISTEMA DE XP ======
    gid = str(message.guild.id)
    uid = str(message.author.id)
    data = load_xp()
    data.setdefault(gid, {})
    now = time.time()
    last = cooldowns.get(uid, 0)
    if now - last > 60:
        cooldowns[uid] = now
        user = data[gid].setdefault(uid, {"xp": 0, "level": 0})
        user["xp"] += 5
        new_level = int(user["xp"] ** 0.5)
        if new_level > user["level"]:
            user["level"] = new_level

            embed = discord.Embed(
                title="🌟 Level Up!",
                description=f"Parabéns {message.author.mention}, você subiu para o **nível {new_level}**!",
                color=discord.Color.gold()
            )
            embed.set_thumbnail(url=message.author.display_avatar.url)
            embed.set_footer(text="Continue interagindo para ganhar mais XP!")
            await message.channel.send(embed=embed, reference=message, mention_author=False, delete_after=15)

        save_xp(data)

    await bot.process_commands(message)

# ===================== SISTEMA DE WARNS =====================
WARN_FILE = "warns.json"
def load_warns():
    if not os.path.exists(WARN_FILE):
        return {}
    with open(WARN_FILE, "r") as f:
        return json.load(f)

def save_warns(data):
    with open(WARN_FILE, "w") as f:
        json.dump(data, f, indent=2)

async def warn_system(member, guild, motivo, auto=False):
    data = load_warns()
    data.setdefault(str(guild.id), {}).setdefault(str(member.id), []).append(motivo)
    save_warns(data)

    warns_count = len(data[str(guild.id)][str(member.id)])
    color = discord.Color.orange()

    if warns_count == 1:
        title = "⚠ Advertência"
        desc = f"{member.mention} recebeu seu **1º aviso**.\nMotivo: {motivo}"
        color = discord.Color.yellow()
    elif warns_count == 2:
        title = "⚠⚠ Reincidência"
        desc = f"{member.mention} recebeu o **2º aviso**.\nMais um e será **banido automaticamente**!\nMotivo: {motivo}"
        color = discord.Color.orange()
    else:
        await member.ban(reason="Auto-ban: 3 warns")
        title = "🚫 Auto-Ban"
        desc = f"{member.mention} foi **banido automaticamente** após **3 avisos**."
        color = discord.Color.red()

    embed = discord.Embed(title=title, description=desc, color=color)
    if not auto:
        embed.set_footer(text=f"Ação por {guild.me.display_name}")
    log = bot.get_channel(LOG_CHANNEL_ID)
    if log:
        await log.send(embed=embed)

# Comando warn
@bot.command()
async def warn(ctx, member: discord.Member, *, motivo: str = "Sem motivo"):
    if not ctx.author.guild_permissions.kick_members:
        return await ctx.send("Sem permissão.")
    await warn_system(member, ctx.guild, motivo)

@bot.command()
async def warns(ctx, member: discord.Member = None):
    member = member or ctx.author
    data = load_warns()
    warns = data.get(str(ctx.guild.id), {}).get(str(member.id), [])
    if not warns:
        return await ctx.send(f"{member.mention} não possui nenhum aviso.")
    embed = discord.Embed(
        title=f"📋 Advertências de {member.display_name}",
        description="\n".join([f"**{i+1}.** {w}" for i, w in enumerate(warns)]),
        color=discord.Color.orange()
    )
    embed.set_footer(text=f"Total: {len(warns)} warns")
    await ctx.send(embed=embed)


# ===================== AJUDA =====================
@bot.command(name="ajuda")
async def ajuda(ctx):
    embed = discord.Embed(
        title="📖 Lista de Comandos",
        description="Aqui estão todos os comandos disponíveis organizados por categoria:",
        color=discord.Color.blurple()
    )
    embed.add_field(name="🎲 Diversão", value="`rolar`, `caraoucoroa`, `adivinhar`, `slot`, `rpg`", inline=False)
    embed.add_field(name="🌐 API", value="`meme`, `gato`", inline=False)
    embed.add_field(name="📊 XP & Ranking", value="`rank`, `leaderboard`", inline=False)
    embed.add_field(name="🛡 Moderação", value="`ban`, `kick`, `mute`, `clear`, `warn`, `warns`", inline=False)
    embed.add_field(name="🎟 Tickets", value="`ticket`", inline=False)
    embed.add_field(name="📊 Enquete", value="`enquete`", inline=False)

    embed.set_footer(text=f"Pedido por {ctx.author.display_name}", icon_url=ctx.author.display_avatar.url)
    embed.set_thumbnail(url=bot.user.display_avatar.url)
    await ctx.send(embed=embed)

# ===================== COMANDOS DE DIVERSÃO =====================
@bot.command()
async def rolar(ctx, dado: str):
    try:
        qtd, resto = dado.lower().split("d")
        qtd = int(qtd)
        mod = 0
        if "+" in resto:
            faces, mod = resto.split("+")
            faces, mod = int(faces), int(mod)
        elif "-" in resto:
            faces, mod = resto.split("-")
            faces, mod = int(faces), -int(mod)
        else:
            faces = int(resto)
        resultados = [random.randint(1, faces) for _ in range(qtd)]
        total = sum(resultados) + mod

        embed = discord.Embed(
            title="🎲 Rolagem de Dados",
            description=f"{ctx.author.mention} rolou **{dado}**",
            color=discord.Color.green()
        )
        embed.add_field(name="Resultados", value=f"{resultados}", inline=False)
        embed.add_field(name="Total", value=f"**{total}**", inline=False)
        await ctx.send(embed=embed)

    except:
        await ctx.send("Formato inválido. Exemplo: `2d6+1`")

@bot.command()
async def caraoucoroa(ctx):
    resultado = random.choice(["Cara", "Coroa"])
    embed = discord.Embed(
        title="🪙 Cara ou Coroa",
        description=f"{ctx.author.mention} jogou a moeda...\nResultado: **{resultado}**",
        color=discord.Color.orange()
    )
    await ctx.send(embed=embed)

@bot.command()
async def adivinhar(ctx, numero: int):
    certo = random.randint(1, 10)
    embed = discord.Embed(
        title="🔮 Adivinhação",
        description=f"{ctx.author.mention}, você chutou **{numero}**!",
        color=discord.Color.purple()
    )
    if numero == certo:
        embed.add_field(name="Resultado", value="🎉 Você acertou!", inline=False)
    else:
        embed.add_field(name="Resultado", value=f"❌ Errou! Eu pensei em **{certo}**.", inline=False)
    await ctx.send(embed=embed)

@bot.command()
async def slot(ctx):
    emojis = ["🍒", "🍋", "🍉", "⭐", "7️⃣"]
    resultado = [random.choice(emojis) for _ in range(3)]
    msg = " | ".join(resultado)
    embed = discord.Embed(title="🎰 Slot Machine", color=discord.Color.red())
    embed.add_field(name="Resultado", value=msg, inline=False)
    if len(set(resultado)) == 1:
        embed.add_field(name="Status", value="🎉 Você GANHOU!", inline=False)
    else:
        embed.add_field(name="Status", value="😢 Tente de novo!", inline=False)
    await ctx.send(embed=embed)

# ===================== API SESSION =====================
session = None
@bot.event
async def on_ready():
    global session
    if session is None:
        session = aiohttp.ClientSession()
    print(f"✅ {bot.user} online!")

# ===================== COMANDOS DE API =====================
@bot.command()
async def meme(ctx):
    async with session.get("https://meme-api.com/gimme") as r:
        if r.status != 200:
            return await ctx.send("Erro ao buscar meme.")
        data = await r.json()
        embed = discord.Embed(
            title=data["title"],
            description=f"Subreddit: r/{data['subreddit']}",
            color=discord.Color.random()
        )
        embed.set_image(url=data["url"])
        await ctx.send(embed=embed)

@bot.command()
async def gato(ctx):
    async with session.get("https://api.thecatapi.com/v1/images/search") as r:
        data = await r.json()
        embed = discord.Embed(
            title="🐱 Gato aleatório!",
            color=discord.Color.orange()
        )
        embed.set_image(url=data[0]["url"])
        await ctx.send(embed=embed)


# ===================== XP RANK =====================
@bot.command()
async def rank(ctx, member: discord.Member = None):
    member = member or ctx.author
    data = load_xp()
    info = data.get(str(ctx.guild.id), {}).get(str(member.id))
    if not info:
        return await ctx.send("Sem XP ainda.")
    embed = discord.Embed(
        title="📊 Rank Pessoal",
        description=f"{member.mention}",
        color=discord.Color.teal()
    )
    embed.add_field(name="XP", value=f"{info['xp']}", inline=True)
    embed.add_field(name="Level", value=f"{info['level']}", inline=True)
    embed.set_thumbnail(url=member.display_avatar.url)
    await ctx.send(embed=embed)

@bot.command()
async def leaderboard(ctx):
    data = load_xp().get(str(ctx.guild.id), {})
    top = sorted(data.items(), key=lambda x: x[1]["xp"], reverse=True)[:10]
    embed = discord.Embed(
        title="🏆 Leaderboard",
        color=discord.Color.gold()
    )
    for i, (uid, info) in enumerate(top, start=1):
        embed.add_field(
            name=f"#{i}",
            value=f"<@{uid}> — {info['xp']} XP (Lvl {info['level']})",
            inline=False
        )
    await ctx.send(embed=embed)

# ===================== MODERAÇÃO (com Embeds) =====================
async def send_embed(ctx, title, description, color):
    embed = discord.Embed(title=title, description=description, color=color)
    embed.set_footer(text=f"Ação por {ctx.author}", icon_url=ctx.author.display_avatar.url)
    await ctx.send(embed=embed)

@bot.command()
async def ban(ctx, member: discord.Member, *, motivo: str="Sem motivo"):
    if not ctx.author.guild_permissions.ban_members:
        return await ctx.send("Sem permissão.")
    await member.ban(reason=motivo)
    await send_embed(ctx, "🔨 Banimento", f"{member} foi banido.\nMotivo: {motivo}", discord.Color.red())

@bot.command()
async def kick(ctx, member: discord.Member, *, motivo: str="Sem motivo"):
    if not ctx.author.guild_permissions.kick_members:
        return await ctx.send("Sem permissão.")
    await member.kick(reason=motivo)
    await send_embed(ctx, "👢 Expulsão", f"{member} foi expulso.\nMotivo: {motivo}", discord.Color.orange())

@bot.command()
async def mute(ctx, member: discord.Member, minutos: int=10):
    if not ctx.author.guild_permissions.moderate_members:
        return await ctx.send("Sem permissão.")
    until = discord.utils.utcnow() + timedelta(minutes=minutos)
    await member.edit(timed_out_until=until)
    await send_embed(ctx, "🔇 Mute", f"{member} foi silenciado por {minutos} minutos.", discord.Color.greyple())

@bot.command()
async def clear(ctx, amount: int=200):
    if not ctx.author.guild_permissions.manage_messages:
        return await ctx.send("Sem permissão.")
    deleted = await ctx.channel.purge(limit=amount)
    await send_embed(ctx, "🧹 Limpeza", f"Foram apagadas {len(deleted)} mensagens.", discord.Color.dark_grey())


# ===================== RPG =====================
@bot.command()
async def rpg(ctx, *, acao: str = None):
    respostas = [
        "🪙 Você encontrou um **tesouro escondido**! 🎁",
        "⚔️ Um **inimigo selvagem** apareceu!",
        "🧪 Você encontrou uma **poção mágica de cura**.",
        "🐉 Um **dragão colossal** surge diante de você!",
        "😱 Você caiu em uma **armadilha mortal**!",
    ]
    if not acao:
        return await ctx.send(f"{ctx.author.mention}, descreva sua ação! Exemplo: `!rpg atacar`")

    embed = discord.Embed(
        title="🏰 RPG Aventura",
        description=f"{ctx.author.mention} decidiu **{acao}**...",
        color=discord.Color.dark_green()
    )
    embed.add_field(name="⚡ Resultado", value=random.choice(respostas), inline=False)
    embed.set_thumbnail(url=ctx.author.display_avatar.url)
    embed.set_footer(text="Sistema de RPG interativo", icon_url=bot.user.display_avatar.url)
    await ctx.send(embed=embed)

# ===================== TICKETS =====================
@bot.command()
async def ticket(ctx):
    embed = discord.Embed(
        title="🎟 Central de Suporte",
        description="Precisa de ajuda? Clique no botão abaixo para abrir um **ticket privado** com a staff.",
        color=discord.Color.blue()
    )
    embed.set_footer(text="Sistema de tickets", icon_url=bot.user.display_avatar.url)

    view = discord.ui.View()

    async def ticket_callback(interaction: discord.Interaction):
        category = ctx.guild.get_channel(TICKET_CATEGORY_ID)
        if not category:
            return await interaction.response.send_message("❌ Categoria de tickets não encontrada.", ephemeral=True)

        existing = discord.utils.get(category.channels, name=f"ticket-{interaction.user.name.lower()}")
        if existing:
            return await interaction.response.send_message(f"⚠️ Você já possui um ticket aberto: {existing.mention}", ephemeral=True)

        channel = await category.create_text_channel(name=f"ticket-{interaction.user.name}")
        await channel.set_permissions(interaction.user, read_messages=True, send_messages=True)
        await channel.set_permissions(ctx.guild.default_role, read_messages=False)

        embed_ticket = discord.Embed(
            title="📩 Ticket Aberto",
            description=f"{interaction.user.mention}, explique seu problema abaixo. A equipe de suporte responderá em breve.",
            color=discord.Color.green()
        )
        embed_ticket.set_footer(text="Use !fechar para encerrar este ticket.")

        await channel.send(embed=embed_ticket)
        await interaction.response.send_message(f"✅ Ticket criado com sucesso: {channel.mention}", ephemeral=True)

    button = discord.ui.Button(
        label="Abrir Ticket",
        style=discord.ButtonStyle.primary,
        emoji="🎟"
    )
    button.callback = ticket_callback
    view.add_item(button)

    await ctx.send(embed=embed, view=view)

# ===================== FECHAR TICKET =====================
@bot.command()
async def fechar(ctx):
    if ctx.channel.name.startswith("ticket-"):
        await ctx.send("🔒 Este ticket será fechado em **5 segundos**...")
        await asyncio.sleep(5)
        await ctx.channel.delete()
    else:
        await ctx.send("❌ Este comando só pode ser usado dentro de um ticket.")

# ===================== ENQUETE =====================
@bot.command()
async def enquete(ctx, *, pergunta: str):
    embed = discord.Embed(
        title="📊 Nova Enquete",
        description=f"**{pergunta}**\n\nVote abaixo reagindo com 👍 ou 👎",
        color=discord.Color.purple()
    )
    embed.set_footer(text=f"Enquete criada por {ctx.author}", icon_url=ctx.author.display_avatar.url)
    embed.set_thumbnail(url=bot.user.display_avatar.url)

    msg = await ctx.send(embed=embed)
    await msg.add_reaction("👍")
    await msg.add_reaction("👎")


# ===================== RUN =====================
bot.run("TOKEN BOT")
