import discord
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv
import os

# --- .env dosyasını yükle ---
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID", 0))

# --- BOT AYARLARI ---
intents = discord.Intents.default()
intents.members = True  # Roldeki üyeleri görebilmek için
bot = commands.Bot(command_prefix="!", intents=intents)

# --- Log gönderme fonksiyonu ---
async def log_gonder(bot: commands.Bot, mesaj: str):
    print(f"[LOG] {mesaj}")  # Konsola yaz
    if LOG_CHANNEL_ID != 0:
        kanal = bot.get_channel(LOG_CHANNEL_ID)
        if kanal:
            await kanal.send(f"📢 {mesaj}")

# --- BOT BAŞLATILDIĞINDA ---
@bot.event
async def on_ready():
    await bot.tree.sync()
    await log_gonder(bot, f"✅ Bot giriş yaptı: {bot.user}")
    print(f"✅ Bot giriş yaptı: {bot.user}")

# --- /dmgönder ---
@bot.tree.command(name="dmgönder", description="Bir kullanıcıya belirli sayıda DM gönderir.")
@app_commands.describe(kisi="Kime gidecek?", sayi="Kaç defa gönderilecek?", icerik="Gönderilecek mesaj")
async def dmgonder(interaction: discord.Interaction, kisi: discord.User, sayi: int, icerik: str):
    if sayi > 10:  # Spam engeli
        await interaction.response.send_message("❌ En fazla 10 DM gönderebilirsin.", ephemeral=True)
        return

    basarili = 0
    for _ in range(sayi):
        try:
            await kisi.send(icerik)
            basarili += 1
        except discord.Forbidden:
            await interaction.response.send_message("❌ Kullanıcının DM'i kapalı.", ephemeral=True)
            return

    await interaction.response.send_message(
        f"✅ {kisi.mention} kullanıcısına {basarili} DM gönderildi.", ephemeral=True
    )
    await log_gonder(bot, f"{interaction.user} → {kisi} kişisine {basarili} DM gönderdi. İçerik: {icerik}")

# --- /mesaj ---
@bot.tree.command(name="mesaj", description="Belirtilen kanala mesaj gönderir.")
@app_commands.describe(icerik="Gönderilecek mesaj", kanal="Mesajın gideceği kanal")
async def mesaj(interaction: discord.Interaction, icerik: str, kanal: discord.TextChannel):
    await kanal.send(icerik)
    await interaction.response.send_message(f"✅ Mesaj {kanal.mention} kanalına gönderildi.", ephemeral=True)
    await log_gonder(bot, f"{interaction.user} → {kanal.mention} kanalına mesaj gönderdi: {icerik}")

# --- /roledm ---
@bot.tree.command(name="roledm", description="Belirtilen roldeki herkese DM gönderir.")
@app_commands.describe(rol="DM gönderilecek rol", icerik="Gönderilecek mesaj")
async def roledm(interaction: discord.Interaction, rol: discord.Role, icerik: str):
    basarili = 0
    for uye in rol.members:
        try:
            await uye.send(icerik)
            basarili += 1
        except discord.Forbidden:
            continue

    await interaction.response.send_message(
        f"✅ {rol.name} rolündeki {basarili} kişiye DM gönderildi.", ephemeral=True
    )
    await log_gonder(bot, f"{interaction.user} → {rol.name} rolündeki {basarili} kişiye DM gönderdi. İçerik: {icerik}")

import basvuru
import mazeret
import hile
import gorus
import rol
import durum

basvuru.setup_basvuru(bot)
mazeret.setup_mazeret(bot)
hile.setup_hile(bot)
gorus.setup_gorus(bot)
rol.setup_rol(bot)


@bot.event
async def setup_hook():
    await durum.setup_durum(bot)

# --- BOTU ÇALIŞTIR ---
bot.run(TOKEN)
