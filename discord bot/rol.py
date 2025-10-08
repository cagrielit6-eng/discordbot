import discord
from discord import app_commands
from discord.ext import commands

class Rol(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="rol-id", description="Sunucudaki tüm rollerin adlarını ve ID'lerini gösterir.")
    async def rol_id(self, interaction: discord.Interaction):
        roles = interaction.guild.roles[::-1]
        role_texts = []
        current_page = ""

        for role in roles:
            if role.is_default():
                continue

            line = f"**{role.name}** — `{role.id}`\n"

            # Eğer ekleyeceğimiz satır 4096 karakter sınırını aşarsa, yeni sayfa aç
            if len(current_page) + len(line) > 4000:
                role_texts.append(current_page)
                current_page = ""

            current_page += line

        if current_page:
            role_texts.append(current_page)

        if not role_texts:
            await interaction.response.send_message("Sunucuda hiç rol bulunamadı.", ephemeral=True)
            return

        await interaction.response.defer(thinking=True, ephemeral=False)

        for i, page in enumerate(role_texts, start=1):
            embed = discord.Embed(
                title=f"{interaction.guild.name} Roller (Sayfa {i}/{len(role_texts)})",
                description=page,
                color=discord.Color.blurple()
            )
            await interaction.followup.send(embed=embed)

def setup_rol(bot):
    bot.tree.add_command(Rol(bot).rol_id)
