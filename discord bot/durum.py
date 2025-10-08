import discord
from discord import app_commands
from discord.ext import commands
import os
from dotenv import load_dotenv

# .env dosyasını yükle
load_dotenv()

# 👑 Sadece bu ID'ye sahip kişi komutu kullanabilir
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

class Durum(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        # Bot açıldığında "İzliyor" durumuna geçer
        activity = discord.Activity(
            type=discord.ActivityType.watching,
            name="Dünyanın en iyi tier listini"
        )
        await self.bot.change_presence(status=discord.Status.online, activity=activity)
        print(f"✅ Bot durumu ayarlandı: İzliyor {activity.name}")

    @app_commands.command(name="durum-ayarla", description="Botun izliyor durumunu değiştirir (sadece admin).")
    async def durum_ayarla(self, interaction: discord.Interaction, *, yeni_durum: str):
        # 🔒 Admin kontrolü
        if interaction.user.id != ADMIN_ID:
            await interaction.response.send_message("❌ Bu komutu sadece bot sahibi kullanabilir.", ephemeral=True)
            return

        activity = discord.Activity(type=discord.ActivityType.watching, name=yeni_durum)
        await self.bot.change_presence(status=discord.Status.online, activity=activity)
        await interaction.response.send_message(f"✅ Bot durumu değiştirildi:\n**İzliyor:** {yeni_durum}")

# ⚙️ Bu fonksiyon async, çünkü bot.add_cog artık await edilmesi gerekiyor
async def setup_durum(bot):
    await bot.add_cog(Durum(bot))
