import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
import json

# --- .env yükle ---
load_dotenv()
BASVURU_KANAL_ID = int(os.getenv("BASVURU_KANAL_ID", 0))
BASVURU_KATEGORI_ID = int(os.getenv("BASVURU_KATEGORI_ID", 0))
BASVURU_YETKILISI_ROLE = int(os.getenv("BASVURU_YETKILISI_ROLE", 0))
LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID", 0))

# open_tickets takibi (isteğe bağlı persist eklersin)
open_tickets = {}

# --- helper: konsol+log ---
async def _log(bot: commands.Bot, mesaj: str):
    # Konsola yaz
    print(f"[BASVURU-LOG] {mesaj}")
    # Eğer LOG kanal ID varsa oraya da at
    if LOG_CHANNEL_ID:
        kanal = bot.get_channel(LOG_CHANNEL_ID)
        if kanal:
            try:
                await kanal.send(f"📢 {mesaj}")
            except Exception as e:
                # log gönderimi başarısızsa yine konsola yaz
                print(f"[BASVURU-LOG] Log kanalı gönderilemedi: {e}")


# --- Ticket panel komutu (manuel çağırınca kanala embed + view gönderir) ---
async def ticket(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    # Hedef kanal (manuel gönderimde embed'i bu kanala atıyoruz)
    channel = interaction.guild.get_channel(BASVURU_KANAL_ID) if BASVURU_KANAL_ID else interaction.channel

    embed = discord.Embed(
        title="Başvuru",
        description=(
        "# Poeanasaga Tierlist Ekibi  💎"
        ),
        color=discord.Color.purple()
    )
    embed.set_image(url="https://cdn.discordapp.com/attachments/1425162109339177052/1425164499618500669/iUXJNjQ.png?ex=68e6975e&is=68e545de&hm=7cf9f6dc1e6af9c9a47e1898742ba85f43062037473a72c1dd288e7c76787c43&")

    view = TicketButtons(interaction.client)
    try:
        await channel.send(embed=embed, view=view)
        await _log(interaction.client, f"{interaction.user} manuel olarak ticket paneli gönderdi. Kanal: {channel.mention}")
        await interaction.followup.send("✅ Başvuru paneli gönderildi.", ephemeral=True)
    except Exception as e:
        await _log(interaction.client, f"Manuel ticket panel gönderilemedi: {e}")
        await interaction.followup.send("❌ Panel gönderilemedi (kanala mesaj atılamıyor).", ephemeral=True)


# --- Ticket butonları (kalıcı) ---
class TicketButtons(discord.ui.View):
    def __init__(self, bot: commands.Bot):
        super().__init__(timeout=None)  # persistent
        self.bot = bot

    @discord.ui.button(label="Başvuru Yap", style=discord.ButtonStyle.green, custom_id="basvuru_open_ticket")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user

        # Basit check
        if user.id in open_tickets:
            await interaction.response.send_message("❌ Zaten açık bir ticket'in var!", ephemeral=True)
            return

        category = guild.get_channel(BASVURU_KATEGORI_ID) if BASVURU_KATEGORI_ID else None
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
        }
        if BASVURU_YETKILISI_ROLE:
            overwrites[guild.get_role(BASVURU_YETKILISI_ROLE)] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)

        channel = await guild.create_text_channel(
            name=f"başvuru-{user.name}-{user.discriminator}",
            category=category,
            overwrites=overwrites,
            reason=f"Yeni başvuru: {user}"
        )

        open_tickets[user.id] = channel.id
        await interaction.response.send_message(f"✅ Ticket açıldı: {channel.mention}", ephemeral=True)

        embed = discord.Embed(
            title="Başvuru Ticketi",
            description=f"Merhaba {user.mention}, başvurunuz alındı. Yetkililer yakında ilgilenecek.\n{'<@&%s>'%BASVURU_YETKILISI_ROLE if BASVURU_YETKILISI_ROLE else ''}",
            color=discord.Color.blue()
        )
        view = CloseButton()
        await channel.send(content=f"{user.mention} {'<@&%s>'%BASVURU_YETKILISI_ROLE if BASVURU_YETKILISI_ROLE else ''}", embed=embed, view=view)
        await _log(self.bot, f"{user} yeni ticket açtı: {channel.mention}")


# --- Close button (generic, persistent) ---
class CloseButton(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Ticket Kapat", style=discord.ButtonStyle.danger, custom_id="basvuru_close_ticket")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Ticket listeden temizle (varsa)
        to_remove = [uid for uid, cid in open_tickets.items() if cid == interaction.channel.id]
        for uid in to_remove:
            del open_tickets[uid]

        await _log(interaction.client, f"{interaction.user} ticket kapattı: {interaction.channel.name}")
        await interaction.channel.delete()


# --- Setup fonksiyonu: import edip çağır -> setup_basvuru(bot) ---
def setup_basvuru(bot: commands.Bot):
    # Slash komut kaydı (manuel atma)
    bot.tree.command(name="ticket", description="Başvuru ticket panelini gönderir.")(ticket)

    # on_ready: sadece view'leri kaydeder + konsola/loga mesaj atar, KANALA MESAJ ATMAMAZ
    async def _on_ready():
        # persistent view'leri kaydet
        bot.add_view(TicketButtons(bot))
        bot.add_view(CloseButton())
        mesaj = "🔄 Panel preview aktifleştirildi — Başvuru butonları yeniden kaydedildi (kanala mesaj atılmadı)."
        print(mesaj)
        if LOG_CHANNEL_ID:
            kanal = bot.get_channel(LOG_CHANNEL_ID)
            if kanal:
                try:
                    await kanal.send(mesaj)
                except Exception as e:
                    print(f"[BASVURU-LOG] Log kanalı bildirimi başarısız: {e}")

    bot.add_listener(_on_ready, "on_ready")
