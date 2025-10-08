import discord
from discord import app_commands
from discord.ext import tasks
import json
import os
import datetime
from dotenv import load_dotenv

load_dotenv()

HILE_ROLE_ID = int(os.getenv("HILE_ROLE_ID", "0"))  # Hile rolü
AUTHORIZED_ROLE_ID = int(os.getenv("AUTHORIZED_ROLE_ID", "0"))  # Yetkili rol
HILE_KONT_CHANNEL_ID = int(os.getenv("HILE_KONT_CHANNEL_ID", "0"))  # Hile log kanalı
DATA_FILE = "hile_list.json"

# JSON dosyası yükle
def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

# JSON dosyası kaydet
def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

hile_data = load_data()

# =======================
#  Timer
# =======================
@tasks.loop(minutes=1)
async def hile_timer(bot):
    now = datetime.datetime.utcnow().timestamp()
    updated = False

    for guild in bot.guilds:
        for user_id, info in list(hile_data.items()):
            if now >= info["end_time"]:
                member = guild.get_member(int(user_id))
                if member:
                    role = guild.get_role(HILE_ROLE_ID)
                    if role and role in member.roles:
                        await member.remove_roles(role, reason="Hile süresi doldu.")
                        print(f"✅ {member} üzerindeki hile rolü kaldırıldı (süre bitti).")

                        # Hile kanalına mesaj
                        channel = bot.get_channel(HILE_KONT_CHANNEL_ID)
                        if channel:
                            embed = discord.Embed(
                                title="⏱️ Hile Süresi Doldu",
                                description=f"{member.mention} artık hile listesinde değil.",
                                color=discord.Color.green()
                            )
                            await channel.send(embed=embed)

                del hile_data[user_id]
                updated = True

    if updated:
        save_data(hile_data)

# =======================
#  Komutlar
# =======================
def setup_hile(bot):

    # -----------------------
    # Hile Ekle
    # -----------------------
    @bot.tree.command(name="hile-ekle", description="Bir oyuncuyu hile listesine ekler.")
    async def hile_ekle(
        interaction: discord.Interaction,
        oyuncu: discord.Member,
        sebep: str,
        ay: int,
        kanit: discord.Attachment   # 👈 Dosya olarak alıyoruz
    ):
        if not any(role.id == AUTHORIZED_ROLE_ID for role in interaction.user.roles):
            await interaction.response.send_message("❌ Bu komutu kullanamazsın.", ephemeral=True)
            return

        role = interaction.guild.get_role(HILE_ROLE_ID)
        if not role:
            await interaction.response.send_message("❌ Hile rolü bulunamadı.", ephemeral=True)
            return

        await oyuncu.add_roles(role, reason="Hile Listesine Gönderildi")

        end_time = datetime.datetime.utcnow() + datetime.timedelta(days=30 * ay)

        # Kanıt url'sini al
        kanit_url = kanit.url

        if str(oyuncu.id) in hile_data:
            hile_data[str(oyuncu.id)]["kanit"].append(kanit_url)
            hile_data[str(oyuncu.id)]["reason"] = sebep
            hile_data[str(oyuncu.id)]["end_time"] = end_time.timestamp()
        else:
            hile_data[str(oyuncu.id)] = {
                "reason": sebep,
                "kanit": [kanit_url],
                "end_time": end_time.timestamp()
            }

        save_data(hile_data)

        # Hile kanalına embed gönder
        channel = bot.get_channel(HILE_KONT_CHANNEL_ID)
        if channel:
            embed = discord.Embed(
                title="🚨 Hile Listesine Gönderildi",
                description=f"{oyuncu.mention} hile listesine eklendi.",
                color=discord.Color.red()
            )
            embed.add_field(name="Sebep", value=sebep, inline=False)
            embed.add_field(name="Süre", value=f"{ay} ay", inline=False)

            for idx, k in enumerate(hile_data[str(oyuncu.id)]["kanit"], start=1):
                embed.add_field(name=f"Kanıt #{idx}", value=k, inline=False)

            # Eğer resim dosyası ise embed'e koy
            if kanit.content_type and kanit.content_type.startswith("image/"):
                embed.set_image(url=kanit_url)

            embed.set_footer(text=f"Ekleme: {interaction.user}")
            await channel.send(embed=embed)

        await interaction.response.send_message(f"✅ {oyuncu.mention} hile listesine gönderildi.", ephemeral=True)

    # -----------------------
    # Hile Kaldır
    # -----------------------
    @bot.tree.command(name="hile-kaldır", description="Bir oyuncuyu hile listesinden kaldırır.")
    async def hile_kaldir(interaction: discord.Interaction, oyuncu: discord.Member):
        if not any(role.id == AUTHORIZED_ROLE_ID for role in interaction.user.roles):
            await interaction.response.send_message("❌ Bu komutu kullanamazsın.", ephemeral=True)
            return

        role = interaction.guild.get_role(HILE_ROLE_ID)
        if role and role in oyuncu.roles:
            await oyuncu.remove_roles(role, reason="Hileden çıkarıldı")

        if str(oyuncu.id) in hile_data:
            del hile_data[str(oyuncu.id)]
            save_data(hile_data)

        channel = bot.get_channel(HILE_KONT_CHANNEL_ID)
        if channel:
            embed = discord.Embed(
                title="✅ Hileden Çıkarıldı",
                description=f"{oyuncu.mention} hile listesinden çıkarıldı.",
                color=discord.Color.green()
            )
            embed.set_footer(text=f"Kaldıran: {interaction.user}")
            await channel.send(embed=embed)

        await interaction.response.send_message(f"✅ {oyuncu.mention} hile listesinden çıkarıldı.", ephemeral=True)

    # -----------------------
    # Hile Listesi
    # -----------------------
    @bot.tree.command(name="hile-listesi", description="Hile listesinde olanları gösterir.")
    async def hile_listesi(interaction: discord.Interaction):
        if not hile_data:
            await interaction.response.send_message("✅ Şu anda hile listesinde kimse yok.", ephemeral=False)
            return

        embed = discord.Embed(title="📋 Hile Listesi", color=discord.Color.red())
        for user_id, info in hile_data.items():
            member = interaction.guild.get_member(int(user_id))
            kalan = int((info["end_time"] - datetime.datetime.utcnow().timestamp()) // 86400)

            kanitlar = "\n".join([f"- {k}" for k in info["kanit"]])
            embed.add_field(
                name=member.display_name if member else f"ID: {user_id}",
                value=f"Sebep: {info['reason']}\nKanıtlar:\n{kanitlar}\nKalan Süre: {kalan} gün",
                inline=False
            )

        await interaction.response.send_message(embed=embed, ephemeral=False)