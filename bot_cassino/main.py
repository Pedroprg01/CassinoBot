import discord
from discord.ext import commands
from blackjack import blackjack_jogo

TOKEN = "token do bot aqui"

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=discord.Intents.all(), help_command=None)

@bot.event
async def on_ready():
    print(f"Bot logado como {bot.user}")

@bot.command()
async def reiniciar(ctx):
    await ctx.send("Reiniciando o bot... 👋")
    await bot.close() 

# --------------------------- Vinte e um

@bot.command()
async def black(ctx):
    await blackjack_jogo(ctx)

bot.run(TOKEN)
