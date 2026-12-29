import discord
from discord.ext import commands
import json
import random
from PIL import Image
import io
from pathlib import Path
import asyncio

bot = commands.Bot(command_prefix="!", intents=discord.Intents.all(), help_command=None)

with open('cheap.json', 'r', encoding='utf-8') as arquivo:
    dados = json.load(arquivo)

class BlackjackView(discord.ui.View):
    def __init__(self, autor, timeout=30):
        super().__init__(timeout=timeout)
        self.autor = autor
        self.valor_escolhido = None  # Receberá 'Hit', 'Stand' ou None (timeout)
        self.message = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user != self.autor:
            await interaction.response.send_message(
                "Somente quem está jogando pode usar estes botões!", 
                ephemeral=True
            )
            return False
        return True

    @discord.ui.button(label="Hit", style=discord.ButtonStyle.green, emoji="➕")
    async def hit(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.valor_escolhido = "Hit"
        self.stop()
        await interaction.response.defer()

    @discord.ui.button(label="Stand", style=discord.ButtonStyle.red, emoji="🛑")
    async def stand(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.valor_escolhido = "Stand"
        self.stop()
        await interaction.response.defer()

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True
        if self.message:
            try:
                await self.message.edit(view=self)
            except discord.NotFound:
                pass

async def embed_blackjack(ctx, cartas, cont, cont_dealer, cartas_dealer, stat_dealer, descricao):
    emojis = {"espadas": "♠️", "ouros": "♦️", "copas": "♥️", "paus": "♣️"}
    
    embed = discord.Embed(
        title=f"🃏 Mão de {ctx.author.display_name}",
        description="",
        color=discord.Color.green()
    )

    caminhos_cartas = []
    for key in cartas:
        embed.description += f"> {cartas[key][0]} {emojis[cartas[key][1]]} \n"

        nome_str = f"{cartas[key][0]}_{cartas[key][1]}"
        posicao = dados["posicao"][cartas[key][1]]

        caminhos_cartas.append(posicao[nome_str])

    embed.description += f"\n **__Contagem:__ {cont}**\n"
    embed.description += f"\n▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"

    if stat_dealer:
        embed.description += f"\n ** 👤 Mão do Dealer**\n"

        for key in cartas_dealer:
                embed.description += f"> {cartas_dealer[key][0]} {emojis[cartas_dealer[key][1]]} \n"

        embed.description += f"\n **__Contagem:__ {cont_dealer}\n**"

    embed.description += f"\n **≫ {descricao}**"
    embed.set_thumbnail(url=ctx.author.display_avatar.url)

    if cont < 21:
        embed.set_footer(text="Você tem 30s.")

    # ///////////////////// Mão do Jogador

    nova_largura = 230  
    nova_altura = 290  

    ajuste_esp = 0
    ajuste_x = 0

    cartas_imagens = []
    for caminho in caminhos_cartas:
        img = Image.open(f"cartas/{caminho}")
        
        img_redimensionada = img.resize((nova_largura, nova_altura), Image.Resampling.LANCZOS)
        cartas_imagens.append(img_redimensionada)

        if len(cartas_imagens) > 2:
            ajuste_x = (25 * (len(cartas_imagens) - 2)) if len(cartas_imagens) != 5 else 50
            ajuste_esp = (15 * (len(cartas_imagens) - 2))

    espacamento_x = (90 - ajuste_esp)

    fundo = Image.open("mesa_black.png")

    posicao_x = (400 - ajuste_x)
    posicao_y = 560

    for carta in cartas_imagens:
        fundo.paste(carta, (posicao_x, posicao_y), carta)
        
        posicao_x += espacamento_x

    # ///////////////////// Mão do Dealer

    caminhos_dealer = []
    for key in cartas_dealer:
        if not stat_dealer and key == "carta_1":
            caminhos_dealer.append("carta_01.png")
            
        else:
            nome_str = f"{cartas_dealer[key][0]}_{cartas_dealer[key][1]}"
            posicao = dados["posicao"][cartas_dealer[key][1]]

            caminhos_dealer.append(posicao[nome_str])

    ajuste_esp = 0
    ajuste_x = 0
    
    dealer_img = []
    for caminho in caminhos_dealer:
        img = Image.open(f"cartas/{caminho}")
        
        img_redimensionada = img.resize((nova_largura, nova_altura), Image.Resampling.LANCZOS)
        dealer_img.append(img_redimensionada)

        if len(dealer_img) > 2:
            ajuste_x = (25 * (len(dealer_img) - 2)) if len(dealer_img) != 5 else 50
            ajuste_esp = (15 * (len(dealer_img) - 2))

    pos_x_dealer = (400 - ajuste_x)
    pos_y_dealer = 20

    espc_x_dealer = (90 - ajuste_esp)

    for carta in dealer_img:
        fundo.paste(carta, (pos_x_dealer, pos_y_dealer), carta)
        
        pos_x_dealer += espc_x_dealer

    # ///////////////////////

    buffer = io.BytesIO()

    fundo.save(buffer, format="PNG")

    buffer.seek(0)

    nome_arquivo = "mao_jogador.png"
    arquivo_discord = discord.File(buffer, filename=nome_arquivo)

    embed.set_image(url=f"attachment://{nome_arquivo}")

    return embed, arquivo_discord

async def blackjack_jogo(ctx):
    cheap = dados["baralho"]
    contagem_player = 0
    contagem_dealer = 0
    status_dealer = False

    def reposicao(cartas_atuais, carta, naipe, cont):
        if isinstance(carta, int):
            cont += carta

        elif carta in ["K", "Q", "J"]:
            cont += 10

        else:
            cont += 1 if ((cont + 11) > 21) else 11
        
        cartas_atuais.remove(carta)

        return cartas_atuais, cont

    def mao_inicial(cartas_primarias, contagem):
        for key in cartas_primarias:
            naipe_escolhido = random.choice(["espadas", "copas", "paus", "ouros"])
            carta = random.choice(cheap.get(naipe_escolhido))

            cartas_primarias.update({
                key: [carta, naipe_escolhido]
                
            })

            cartas_atuais = cheap.get(naipe_escolhido)
            cartas_atuais, contagem = reposicao(cartas_atuais, carta, naipe_escolhido, contagem)

        return cartas_primarias, contagem

    cartas_dealer = {"carta_1": [], "carta_2": []}
    cartas_dealer, contagem_dealer = mao_inicial(cartas_dealer, contagem_dealer)

    cartas_player = {"carta_1": [], "carta_2": []}
    cartas_player, contagem_player = mao_inicial(cartas_player, contagem_player)

    desc = "Pegar mais uma carta?" if contagem_player != 21 else "🎉 Você ganhou!"
    embed_atual, arquivo = await embed_blackjack(ctx, cartas_player, contagem_player, contagem_dealer, cartas_dealer, status_dealer, desc)

    view = BlackjackView(ctx.author) if contagem_player < 21 else None

    msg = await ctx.send(embed=embed_atual, view=view, file=arquivo)

    timeout = await view.wait()

    if timeout:
        for child in view.children:
            child.disabled = True 

        desc = "⏰ Seu tempo acabou!"
        embed_atual, arquivo = await embed_blackjack(ctx, cartas_player, contagem_player, contagem_dealer, cartas_dealer, status_dealer, desc)

        embed_atual.set_footer(text="")

        await msg.edit(embed=embed_atual, attachments=[arquivo], view=view)

    else:
        blackjack = (contagem_player == 21)

        end = False
        quant = 2
        while end is False and not blackjack:
            quant += 1

            if quant == 6:
                desc = "🚫 Você atingiu o máximo de 5 cartas!"

                embed_atual, arquivo_novo = await embed_blackjack(ctx, cartas_player, contagem_player, contagem_dealer, cartas_dealer, status_dealer, desc)

                embed_atual.set_footer(text="")

                msg = await ctx.send(embed=embed_atual, view=None, file=arquivo_novo)

                break
            
            if view.valor_escolhido == "Hit":
                naipe = random.choice(["espadas", "copas", "paus", "ouros"])
                card = random.choice(cheap.get(naipe))

                cartas_player.update({
                    f"cartas_{quant}": [card, naipe]

                })

                cartas_atuais = cheap.get(naipe)
                cartas_atuais, contagem_player = reposicao(cartas_atuais, card, naipe, contagem_player)

                if not (contagem_player < 21):
                    embed_atual.set_footer(text="")

                    end = True

                view = BlackjackView(ctx.author) if contagem_player < 21 else None

                embed_atual, arquivo_novo = await embed_blackjack(ctx, cartas_player, contagem_player, contagem_dealer, cartas_dealer, status_dealer, desc)

                await msg.edit(embed=embed_atual, attachments=[arquivo_novo], view=view)

                timeout = await view.wait() if view != None else None

                if not contagem_player < 21 or timeout:
                    break

                if timeout:
                    for child in view.children:
                        child.disabled = True 
            
                    desc = "⏰ Seu tempo acabou!"
                    embed_atual, arquivo = await embed_blackjack(ctx, cartas_player, contagem_player, contagem_dealer, cartas_dealer, status_dealer, desc)

                    embed_atual.set_footer(text="")

                    await msg.edit(embed=embed_atual, attachments=[arquivo_novo], view=view)

                    break
            
            if view.valor_escolhido == "Stand":
                desc = "🛑 Você parou!"
                embed_atual, arquivo_novo = await embed_blackjack(ctx, cartas_player, contagem_player, contagem_dealer, cartas_dealer, status_dealer, desc)

                embed_atual.set_footer(text="")

                await msg.edit(embed=embed_atual, attachments=[arquivo_novo], view=None)

                break

    winner = ""

    status_dealer = True

    embed_atual, arquivo_novo = await embed_blackjack(ctx, cartas_player, contagem_player, contagem_dealer, cartas_dealer, status_dealer, desc)
    
    await msg.edit(embed=embed_atual, attachments=[arquivo_novo])

    await asyncio.sleep(2)

    while contagem_dealer < 17:
        naipe = random.choice(["espadas", "copas", "paus", "ouros"])
        card = random.choice(cheap.get(naipe))

        cartas_dealer.update({
            f"cartas_{quant}": [card, naipe]

        })
    
        cartas_atuais = cheap.get(naipe)
        cartas_atuais, contagem_dealer = reposicao(cartas_atuais, card, naipe, contagem_dealer)

        embed_atual, arquivo_novo = await embed_blackjack(ctx, cartas_player, contagem_player, contagem_dealer, cartas_dealer, status_dealer, desc)

        await msg.edit(embed=embed_atual, attachments=[arquivo_novo])

        await asyncio.sleep(2)

    if contagem_dealer < contagem_player or contagem_dealer > 21:
        winner = "jogador"

    elif contagem_dealer == contagem_player: 
        winner = "draw"

    else:
        winner = "dealer"

    desc = f"Ganhador: {winner}"
    embed_atual, arquivo_novo = await embed_blackjack(ctx, cartas_player, contagem_player, contagem_dealer, cartas_dealer, status_dealer, desc)
    
    await msg.edit(embed=embed_atual, attachments=[arquivo_novo])