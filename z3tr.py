import discord
from discord.ext import commands
import asyncio
import json
import os
from datetime import datetime

# Bot setup
intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# Configuration
TOKEN = 'MTUyNjUyMzMzOTMwNzM1MjExNA.Gz_wWq.MM2YpMmpnJhkdHgJKLxdq1oV6pbhpFAmOch9Hs'
EMBED_COLOR = 12287

# Global variables
warnings_data = {}
WARNINGS_FILE = 'warnings.json'

# Load warnings on startup
def load_warnings():
    global warnings_data
    if os.path.exists(WARNINGS_FILE):
        with open(WARNINGS_FILE, "r") as f:
            warnings_data = json.load(f)

# Save warnings
def save_warnings():
    with open(WARNINGS_FILE, "w") as f:
        json.dump(warnings_data, f, indent=4)

# Events
@bot.event
async def on_ready():
    load_warnings()
    print(f'{bot.user} has connected to Discord!')
    print(f'Bot is in {len(bot.guilds)} guilds')
    await bot.change_presence(activity=discord.Game(name="!help"), status=discord.Status.online)

# Welcome message
@bot.event
async def on_member_join(member):
    channel = bot.get_channel(1526517567890395270)
    if channel:
        embed = discord.Embed(
            title="Welcome to the server!",
            description=f"Welcome {member.mention} to {member.guild.name}!",
            color=EMBED_COLOR,
            timestamp=datetime.utcnow()
        )
        embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
        await channel.send(embed=embed)

# Moderation logging
async def log_action(action, moderator, target, reason):
    channel = bot.get_channel(1526522751563599946)
    if channel:
        embed = discord.Embed(
            title=f"Moderation Action: {action}",
            color=EMBED_COLOR,
            timestamp=datetime.utcnow()
        )
        embed.add_field(name="Moderator", value=moderator.mention)
        embed.add_field(name="Target", value=target.mention)
        embed.add_field(name="Reason", value=reason)
        await channel.send(embed=embed)

# Warn commands
@bot.command(name='warn')
@commands.has_permissions(kick_members=True)
async def warn(ctx, member: discord.Member, *, reason="No reason provided"):
    """Warn a member"""
    global warnings_data
    if str(member.id) not in warnings_data:
        warnings_data[str(member.id)] = []
    warnings_data[str(member.id)].append({
        "reason": reason,
        "moderator": str(ctx.author.id),
        "timestamp": datetime.utcnow().isoformat()
    })
    save_warnings()
    embed = discord.Embed(title="⚠️ Member Warned", description=f"{member.mention} has been warned", color=discord.Color.yellow(), timestamp=datetime.utcnow())
    embed.add_field(name="Reason", value=reason)
    embed.add_field(name="Moderator", value=ctx.author.mention)
    embed.add_field(name="Total Warnings", value=len(warnings_data[str(member.id)]))
    await ctx.send(embed=embed)

@bot.command(name='warnings')
@commands.has_permissions(kick_members=True)
async def view_warnings(ctx, member: discord.Member):
    """View warnings for a member"""
    global warnings_data
    if str(member.id) not in warnings_data or not warnings_data[str(member.id)]:
        await ctx.send(f"✅ {member.mention} has no warnings!")
        return
    embed = discord.Embed(title=f"Warnings for {member.name}", color=discord.Color.yellow(), timestamp=datetime.utcnow())
    for i, warning in enumerate(warnings_data[str(member.id)], 1):
        embed.add_field(name=f"Warning #{i}", value=f"Reason: {warning['reason']}\nModerator: <@{warning['moderator']}>\nDate: {warning['timestamp'][:19]}", inline=False)
    await ctx.send(embed=embed)

@bot.command(name='clearwarns')
@commands.has_permissions(administrator=True)
async def clear_warns(ctx, member: discord.Member):
    """Clear all warnings for a member"""
    global warnings_data
    if str(member.id) in warnings_data:
        warnings_data[str(member.id)] = []
        save_warnings()
        await ctx.send(f"✅ Cleared all warnings for {member.mention}")
    else:
        await ctx.send("❌ That member has no warnings!")

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You don't have permission to use this command!")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ Missing required argument. Use `!help {ctx.command}`")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("❌ Invalid argument provided!")
    else:
        await ctx.send(f"❌ An error occurred: {str(error)}")

@bot.command(name='kick')
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason="No reason provided"):
    """Kick a member from the server"""
    try:
        await member.kick(reason=reason)
        embed = discord.Embed(title="✅ Member Kicked", description=f"{member.mention} has been kicked", color=discord.Color.orange(), timestamp=datetime.utcnow())
        embed.add_field(name="Reason", value=reason)
        embed.add_field(name="Moderator", value=ctx.author.mention)
        await ctx.send(embed=embed)
        await log_action("Kick", ctx.author, member, reason)
    except discord.Forbidden:
        await ctx.send("❌ I don't have permission to kick that member!")

@bot.command(name='ban')
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason="No reason provided"):
    """Ban a member from the server"""
    try:
        await member.ban(reason=reason)
        embed = discord.Embed(title="✅ Member Banned", description=f"{member.mention} has been banned", color=discord.Color.red(), timestamp=datetime.utcnow())
        embed.add_field(name="Reason", value=reason)
        embed.add_field(name="Moderator", value=ctx.author.mention)
        await ctx.send(embed=embed)
        await log_action("Ban", ctx.author, member, reason)
    except discord.Forbidden:
        await ctx.send("❌ I don't have permission to ban that member!")

@bot.command(name='softban')
@commands.has_permissions(ban_members=True)
async def softban(ctx, member: discord.Member, *, reason="No reason provided"):
    """Softban a member (ban and unban to clear messages)"""
    try:
        await member.ban(reason=f"Softban: {reason}")
        await member.unban(member, reason=f"Softban removed: {reason}")
        embed = discord.Embed(title="✅ Member Softbanned", description=f"{member.mention} has been softbanned (messages cleared)", color=discord.Color.purple(), timestamp=datetime.utcnow())
        embed.add_field(name="Reason", value=reason)
        embed.add_field(name="Moderator", value=ctx.author.mention)
        await ctx.send(embed=embed)
    except discord.Forbidden:
        await ctx.send("❌ I don't have permission to softban that member!")

@bot.command(name='unban')
@commands.has_permissions(ban_members=True)
async def unban(ctx, *, member):
    """Unban a member by name#discriminator"""
    banned_users = await ctx.guild.bans()
    member_name, member_discriminator = member.split('#')
    for ban_entry in banned_users:
        user = ban_entry.user
        if (user.name, user.discriminator) == (member_name, member_discriminator):
            await ctx.guild.unban(user)
            await ctx.send(f"✅ Unbanned {user.mention}")
            return
    await ctx.send(f"❌ Couldn't find user {member}")

@bot.command(name='mute')
@commands.has_permissions(manage_roles=True)
async def mute(ctx, member: discord.Member, *, reason="No reason provided"):
    """Mute a member"""
    muted_role = discord.utils.get(ctx.guild.roles, name="Muted")
    if not muted_role:
        muted_role = await ctx.guild.create_role(name="Muted")
        for channel in ctx.guild.channels:
            await channel.set_permissions(muted_role, send_messages=False, add_reactions=False)
    await member.add_roles(muted_role, reason=reason)
    embed = discord.Embed(title="🔇 Member Muted", description=f"{member.mention} has been muted", color=discord.Color.light_gray(), timestamp=datetime.utcnow())
    embed.add_field(name="Reason", value=reason)
    embed.add_field(name="Moderator", value=ctx.author.mention)
    await ctx.send(embed=embed)

@bot.command(name='unmute')
@commands.has_permissions(manage_roles=True)
async def unmute(ctx, member: discord.Member):
    """Unmute a member"""
    muted_role = discord.utils.get(ctx.guild.roles, name="Muted")
    if muted_role and muted_role in member.roles:
        await member.remove_roles(muted_role)
        await ctx.send(f"✅ {member.mention} has been unmuted")
    else:
        await ctx.send("❌ That member is not muted!")

@bot.command(name='clear')
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount: int):
    """Clear a specific number of messages"""
    if amount < 1 or amount > 100:
        await ctx.send("❌ Amount must be between 1 and 100!")
        return
    deleted = await ctx.channel.purge(limit=amount + 1)
    msg = await ctx.send(f"✅ Deleted {len(deleted)-1} messages!")
    await asyncio.sleep(3)
    await msg.delete()

@bot.command(name='purge')
@commands.has_permissions(manage_messages=True)
async def purge(ctx, amount: int, member: discord.Member = None):
    """Purge messages from a specific member"""
    if amount < 1 or amount > 100:
        await ctx.send("❌ Amount must be between 1 and 100!")
        return
    def check(message):
        return not member or message.author == member
    deleted = await ctx.channel.purge(limit=amount, check=check)
    msg = await ctx.send(f"✅ Deleted {len(deleted)} messages!")
    await asyncio.sleep(3)
    await msg.delete()

@bot.command(name='slowmode')
@commands.has_permissions(manage_channels=True)
async def slowmode(ctx, seconds: int):
    """Set slowmode for the current channel"""
    if seconds < 0:
        await ctx.send("❌ Seconds cannot be negative!")
        return
    await ctx.channel.edit(slowmode_delay=seconds)
    if seconds == 0:
        await ctx.send("✅ Slowmode disabled!")
    else:
        await ctx.send(f"✅ Slowmode set to {seconds} seconds!")

@bot.command(name='lock')
@commands.has_permissions(manage_channels=True)
async def lock(ctx, channel: discord.TextChannel = None):
    """Lock a channel"""
    channel = channel or ctx.channel
    overwrite = channel.overwrites_for(ctx.guild.default_role)
    overwrite.send_messages = False
    await channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)
    await ctx.send(f"🔒 {channel.mention} has been locked!")

@bot.command(name='unlock')
@commands.has_permissions(manage_channels=True)
async def unlock(ctx, channel: discord.TextChannel = None):
    """Unlock a channel"""
    channel = channel or ctx.channel
    overwrite = channel.overwrites_for(ctx.guild.default_role)
    overwrite.send_messages = None
    await channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)
    await ctx.send(f"🔓 {channel.mention} has been unlocked!")

@bot.command(name='voicekick')
@commands.has_permissions(move_members=True)
async def voicekick(ctx, member: discord.Member):
    """Kick a member from voice channel"""
    if member.voice and member.voice.channel:
        await member.move_to(None)
        await ctx.send(f"✅ Kicked {member.mention} from voice channel!")
    else:
        await ctx.send("❌ That member is not in a voice channel!")

@bot.command(name='nick')
@commands.has_permissions(manage_nicknames=True)
async def nickname(ctx, member: discord.Member, *, nickname: str = None):
    """Change a member's nickname"""
    try:
        await member.edit(nick=nickname)
        if nickname:
            await ctx.send(f"✅ Changed {member.mention}'s nickname to {nickname}")
        else:
            await ctx.send(f"✅ Reset {member.mention}'s nickname")
    except discord.Forbidden:
        await ctx.send("❌ I don't have permission to change that member's nickname!")

@bot.command(name='ping')
async def ping(ctx):
    """Check bot latency"""
    latency = round(bot.latency * 1000)
    await ctx.send(f"🏓 Pong! Latency: {latency}ms")

@bot.command(name='userinfo')
async def userinfo(ctx, member: discord.Member = None):
    """Get information about a user"""
    member = member or ctx.author
    embed = discord.Embed(title=f"User Info - {member.name}", color=EMBED_COLOR, timestamp=datetime.utcnow())
    embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
    embed.add_field(name="ID", value=member.id, inline=False)
    embed.add_field(name="Joined Server", value=member.joined_at.strftime("%Y-%m-%d %H:%M:%S"), inline=True)
    embed.add_field(name="Joined Discord", value=member.created_at.strftime("%Y-%m-%d %H:%M:%S"), inline=True)
    embed.add_field(name="Bot", value=member.bot, inline=True)
    await ctx.send(embed=embed)

@bot.command(name='serverinfo')
async def serverinfo(ctx):
    """Get information about the server"""
    guild = ctx.guild
    embed = discord.Embed(title=guild.name, color=EMBED_COLOR, timestamp=datetime.utcnow())
    if guild.icon:
        embed.set_thumbnail(url=guild.icon.url)
    embed.add_field(name="Owner", value=guild.owner.mention, inline=True)
    embed.add_field(name="ID", value=guild.id, inline=True)
    embed.add_field(name="Members", value=guild.member_count, inline=True)
    embed.add_field(name="Channels", value=len(guild.channels), inline=True)
    embed.add_field(name="Roles", value=len(guild.roles), inline=True)
    await ctx.send(embed=embed)

@bot.command(name='help')
async def custom_help(ctx, command_name: str = None):
    """Show all commands or info about a specific command"""
    if command_name:
        command = bot.get_command(command_name)
        if command:
            embed = discord.Embed(title=f"Command: {command.name}", description=command.help or "No description available", color=EMBED_COLOR)
            embed.add_field(name="Usage", value=f"`!{command.name} {command.signature}`", inline=False)
            await ctx.send(embed=embed)
        else:
            await ctx.send(f"❌ Command '{command_name}' not found!")
        return
    embed = discord.Embed(title="Bot Commands", description="Here are all available commands:", color=EMBED_COLOR)
    commands_list = [cmd.name for cmd in bot.commands if not cmd.hidden]
    if commands_list:
        embed.add_field(name="Commands", value="\n".join([f"`!{cmd}`" for cmd in commands_list]), inline=False)
    else:
        embed.add_field(name="Commands", value="No commands loaded", inline=False)
    embed.set_footer(text=f"Use !help <command> for more info")
    await ctx.send(embed=embed)

if __name__ == "__main__":
    print("Starting bot...")
    try:
        bot.run(TOKEN)
    except Exception as e:
        print(f"Error: {e}")
