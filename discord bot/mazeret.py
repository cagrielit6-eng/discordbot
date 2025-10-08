# mazeret.py
import os
import json
import discord
from discord.ext import commands
from datetime import datetime
from dotenv import load_dotenv
import copy

load_dotenv()

MAZERET_LOG_FILE = os.getenv("MAZERET_LOG_FILE", "mazeret_log.json")
MAZERET_MAPPING_FILE = os.getenv("MAZERET_MAPPING_FILE", "mazeret_dm_map.json")
MAZERET_CHANNEL_ID = int(os.getenv("MAZERET_CHANNEL_ID", 0))  # Onaylanınca gönderilecek kanal
LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID", 0))          # persistent aktif mesajı atılacak log kanalı (opsiyonel)

# Dosyalar yoksa oluştur
if not os.path.exists(MAZERET_LOG_FILE):
    with open(MAZERET_LOG_FILE, "w", encoding="utf-8") as f:
        json.dump([], f, ensure_ascii=False, indent=4)

if not os.path.exists(MAZERET_MAPPING_FILE):
    with open(MAZERET_MAPPING_FILE, "w", encoding="utf-8") as f:
        json.dump({}, f, ensure_ascii=False, indent=4)


def _load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def _save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


# --- Modal (PREVIEW'e dokunulmadı) ---
class MazeretModal(discord.ui.Modal, title="📋 Mazeret Formu"):
    def __init__(self, bot: commands.Bot):
        super().__init__(timeout=None)
        self.bot = bot

        self.yetkili = discord.ui.TextInput(
            label="Mazeretli Yetkili",
            placeholder="Adınızı veya Discord kullanıcı adınızı girin.",
            required=True,
        )
        self.sebep = discord.ui.TextInput(
            label="Mazeret Sebebi",
            style=discord.TextStyle.paragraph,
            placeholder="Mazeret sebebinizi yazın.",
            required=True,
        )
        self.sure = discord.ui.TextInput(
            label="Mazeret Süresi",
            placeholder="Örn: 2 gün, 3 saat",
            required=True,
        )

        self.add_item(self.yetkili)
        self.add_item(self.sebep)
        self.add_item(self.sure)

    async def on_submit(self, interaction: discord.Interaction):
        # 1) veriyi JSON dosyasına kaydet (başvuru arşivi)
        entry = {
            "yetkili": self.yetkili.value,
            "sebep": self.sebep.value,
            "sure": self.sure.value,
            "user": f"{interaction.user}",
            "user_id": interaction.user.id,
            "timestamp": datetime.utcnow().isoformat()
        }
        log_data = _load_json(MAZERET_LOG_FILE)
        log_data.append(entry)
        _save_json(MAZERET_LOG_FILE, log_data)

        # 2) embed oluştur
        embed = discord.Embed(title="📋 Yeni Mazeret Başvurusu", color=discord.Color.orange())
        embed.add_field(name="👤 Yetkili", value=self.yetkili.value, inline=False)
        embed.add_field(name="📝 Sebep", value=self.sebep.value, inline=False)
        embed.add_field(name="⏰ Süre", value=self.sure.value, inline=False)
        embed.set_footer(text=f"Başvuran: {interaction.user} • {datetime.utcnow().strftime('%d.%m.%Y %H:%M')}")

        # 3) Admin'e DM olarak gönder (DM message.id'yi map'e kaydet)
        #    DM mesajı gönderdikten sonra interaction.response'a dönüş yapılır.
        try:
            view = OnayView(self.bot)  # persistent view instance (callbacks kullanacak mapping ile)
            dm_message = await interaction.user.send(embed=embed, view=view)
        except Exception:
            # Eğer DM atılamazsa kullanıcıya ephemeral bildir
            await interaction.response.send_message("⚠️ DM gönderilemedi — lütfen DM'lerini aç.", ephemeral=True)
            return

        # 4) DM mesaj id'si <-> başvuru verisi map'ine kaydet
        mapping = _load_json(MAZERET_MAPPING_FILE)
        # Serialize minimal embed data (başvuru verisi yeterli)
        mapping[str(dm_message.id)] = {
            "entry": entry
        }
        _save_json(MAZERET_MAPPING_FILE, mapping)

        # 5) kullanıcıya ephemeral dönüş
        await interaction.response.send_message("✅ Mazeret başvurun alındı. Yetkiliye DM olarak iletildi.", ephemeral=True)


# --- Onay / Reddet View (persistent) ---
# callbacks bakarken interaction.message.id kullanacağız ve mapping dosyasından veriyi çekeceğiz.
class OnayView(discord.ui.View):
    def __init__(self, bot: commands.Bot):
        super().__init__(timeout=None)  # persistent
        self.bot = bot

    @discord.ui.button(label="✅ Onayla", style=discord.ButtonStyle.success, custom_id="mazeret_onay")
    async def onayla(self, interaction: discord.Interaction, button: discord.ui.Button):
        # 1) mapping'den dm message id'ye ait veriyi al
        dm_msg_id = str(interaction.message.id)
        mapping = _load_json(MAZERET_MAPPING_FILE)
        data = mapping.get(dm_msg_id)
        if not data:
            await interaction.response.send_message("❌ Başvuru verisi bulunamadı (mapping yok).", ephemeral=True)
            return

        entry = data["entry"]

        # 2) oluşturulacak embed (yeni kopya)
        embed = discord.Embed(title="📋 Onaylanan Mazeret", color=discord.Color.green())
        embed.add_field(name="👤 Yetkili", value=entry["yetkili"], inline=False)
        embed.add_field(name="📝 Sebep", value=entry["sebep"], inline=False)
        embed.add_field(name="⏰ Süre", value=entry["sure"], inline=False)
        embed.set_footer(text=f"Onaylayan: {interaction.user} • {datetime.utcnow().strftime('%d.%m.%Y %H:%M')}")

        # 3) hedef kanala gönder
        kanal = self.bot.get_channel(MAZERET_CHANNEL_ID)
        if not kanal:
            await interaction.response.send_message("❌ Mazeret kanalı ayarlı değil veya bulunamadı.", ephemeral=True)
            return

        await kanal.send(embed=embed)

        # 4) DM mesajını güncelle (kullanıcıya bilgi)
        try:
            await interaction.response.edit_message(content="✅ Başvuru onaylandı ve kanala gönderildi.", view=None)
        except Exception:
            # Eğer edit başarısızsa, fallback ephemeral
            await interaction.response.send_message("✅ Başvuru onaylandı ve kanala gönderildi.", ephemeral=True)

        # 5) mapping'den temizle (isteğe göre saklanabilir)
        mapping.pop(dm_msg_id, None)
        _save_json(MAZERET_MAPPING_FILE, mapping)

    @discord.ui.button(label="❌ Reddet", style=discord.ButtonStyle.danger, custom_id="mazeret_red")
    async def reddet(self, interaction: discord.Interaction, button: discord.ui.Button):
        dm_msg_id = str(interaction.message.id)
        mapping = _load_json(MAZERET_MAPPING_FILE)
        data = mapping.get(dm_msg_id)
        if not data:
            await interaction.response.send_message("❌ Başvuru verisi bulunamadı (mapping yok).", ephemeral=True)
            return

        entry = data["entry"]

        # create embed for rejected (sadece bilgi or istenirse kanala da gidebilir)
        embed = discord.Embed(title="📋 Reddedilen Mazeret", color=discord.Color.red())
        embed.add_field(name="👤 Yetkili", value=entry["yetkili"], inline=False)
        embed.add_field(name="📝 Sebep", value=entry["sebep"], inline=False)
        embed.add_field(name="⏰ Süre", value=entry["sure"], inline=False)
        embed.set_footer(text=f"Reddeden: {interaction.user} • {datetime.utcnow().strftime('%d.%m.%Y %H:%M')}")

        # send to channel as you requested: reddet de kanala düşsün
        kanal = self.bot.get_channel(MAZERET_CHANNEL_ID)
        if kanal:
            await kanal.send(embed=embed)

        try:
            await interaction.response.edit_message(content="❌ Başvuru reddedildi ve kanala gönderildi.", view=None)
        except Exception:
            await interaction.response.send_message("❌ Başvuru reddedildi ve kanala gönderildi.", ephemeral=True)

        mapping.pop(dm_msg_id, None)
        _save_json(MAZERET_MAPPING_FILE, mapping)


# --- Panel View (kullanıcı paneli, persistent) ---
class MazeretView(discord.ui.View):
    def __init__(self, bot: commands.Bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="➕ Mazeret Oluştur", style=discord.ButtonStyle.primary, custom_id="mazeret_olustur")
    async def create_excuse(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(MazeretModal(self.bot))


# --- setup fonksiyonu (kullan: import mazeret; mazeret.setup_mazeret(bot)) ---
def setup_mazeret(bot: commands.Bot):
    # slash komut
    @bot.tree.command(name="mazeretpanel", description="Mazeret panelini gönderir.")
    async def _mazeretpanel(interaction: discord.Interaction):
        await interaction.channel.send("📋 Mazeret oluşturmak için butona tıklayın:", view=MazeretView(bot))
        await interaction.response.send_message("✅ Mazeret paneli gönderildi (kullanıcılar buradan formu açabilecek).", ephemeral=True)

    # on_ready listener: persistent view'leri kaydet ve log at
    async def _on_ready_listener():
        try:
            bot.add_view(MazeretView(bot))
            bot.add_view(OnayView(bot))
            msg = "✅ Mazeret persistent view aktif edildi (butonlar kaydedildi)."
            print(msg)
            if LOG_CHANNEL_ID:
                kanal = bot.get_channel(LOG_CHANNEL_ID)
                if kanal:
                    try:
                        await kanal.send(msg)
                    except Exception as e:
                        print(f"[MAZERET] Log kanalı bildirim hata: {e}")
        except Exception as e:
            print(f"[MAZERET] on_ready listener hatası: {e}")

    bot.add_listener(_on_ready_listener, "on_ready")
