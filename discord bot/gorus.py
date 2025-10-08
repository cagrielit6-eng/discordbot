import discord
from discord import app_commands
import datetime
import os
from dotenv import load_dotenv

load_dotenv()

TESTER_GORUS_CHANNEL_ID = int(os.getenv("TESTER_GORUS_CHANNEL_ID", "0"))
TESTER_ROLE_ID = int(os.getenv("TESTER_ROLE_ID", "0"))

# kullanıcı -> son görüş zamanı
last_feedback = {}

def setup_gorus(bot):

    @bot.tree.command(name="görüş", description="Bir testeri 1-10 arasında değerlendir ve görüşünü bildir.")
    async def gorus(
        interaction: discord.Interaction,
        tester: discord.Member,
        puan: app_commands.Range[int, 1, 10],
        yorum: str = "Yorum belirtilmedi."
    ):
        now = datetime.datetime.utcnow()

        # Tester rolünü bul
        tester_role = interaction.guild.get_role(TESTER_ROLE_ID)
        if not tester_role:
            await interaction.response.send_message("❌ Tester rolü bulunamadı. Admin ayarlasın.", ephemeral=True)
            return

        # Seçilen kişi tester rolüne sahip mi kontrol et
        if tester_role not in tester.roles:
            await interaction.response.send_message(
                f"❌ {tester.mention} bir **Tester** değil. Sadece Tester rolüne sahip kişiler değerlendirilebilir.",
                ephemeral=True
            )
            return

        # Cooldown kontrol (24 saat)
        if interaction.user.id in last_feedback:
            diff = (now - last_feedback[interaction.user.id]).total_seconds()
            if diff < 86400:  # 24 saat
                kalan = int((86400 - diff) // 3600)
                await interaction.response.send_message(
                    f"❌ Günde 1 kez görüş bildirebilirsin. Kalan süre: {kalan} saat.",
                    ephemeral=True
                )
                return

        # Kanalı bul
        channel = interaction.guild.get_channel(TESTER_GORUS_CHANNEL_ID)
        if not channel:
            await interaction.response.send_message("❌ Görüş kanalı bulunamadı.", ephemeral=True)
            return

        # Embed mesaj
        embed = discord.Embed(
            title="📝 Yeni Tester Görüşü",
            color=discord.Color.blue(),
            timestamp=now
        )
        embed.add_field(name="👤 Tester", value=tester.mention, inline=True)
        embed.add_field(name="⭐ Puan", value=f"{puan}/10", inline=True)
        embed.add_field(name="💬 Yorum", value=yorum, inline=False)
        embed.set_footer(text=f"Görüş bildiren: {interaction.user}")

        await channel.send(embed=embed)

        # Kullanıcıya geri dönüş
        await interaction.response.send_message("✅ Görüşün başarıyla gönderildi.", ephemeral=True)

        # Kaydet
        last_feedback[interaction.user.id] = now

    # Bot açıldığında sync
    @bot.event
    async def on_ready():
        try:
            synced = await bot.tree.sync()
            print(f"✅ Görüş komutu senkronize edildi. ({len(synced)} komut)")
        except Exception as e:
            print(f"❌ Görüş komutu senkronizasyon hatası: {e}")
