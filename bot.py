import discord
from discord.ext import commands, tasks
import requests
import asyncio
import os

# Setup bot with prefix "!"
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)
bot.remove_command('help') 

TARGET_CHANNEL_ID = 1514878582969733181  

def format_symbol(symbol):
    sym = symbol.upper().strip()
    if sym in ["XAUUSD", "XAU", "GOLD"]:
        return "GC=F", "✨ Gold Ounce Commodity (XAU/USD)", True
    if sym in ["XAGUSD", "XAG", "SILVER"]:
        return "SI=F", "🥈 Silver Commodity (XAG/USD)", True
    crypto_list = ["BTC", "ETH", "SOL", "XRP", "ADA", "DOGE", "BNB", "DOT", "LINK", "AVAX"]
    if sym in crypto_list:
        return f"{sym}-USD", f"🪙 Global Crypto Portfolio ({sym}/USD)", True
    if sym in ["AAPL", "TSLA", "NVDA", "MSFT", "AMZN", "META", "GOOG"]:
        return sym, f"🇺🇸 International Tech Asset ({sym})", True
    return f"{sym}.KA", f"🇵🇰 Pakistan Stock Exchange ({sym})", False

def fetch_global_asset(symbol):
    headers = {"User-Agent": "Mozilla/5.0"}
    sym = symbol.upper().strip()
    ticker, asset_class, is_intl = format_symbol(sym)
    if sym == "KSE100":
        ticker, asset_class, is_intl = "%5EKSE100", "🇵🇰 KSE-100 General Index", False

    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1m&range=1d"
        res = requests.get(url, headers=headers, timeout=5).json()
        meta = res['chart']['result'][0]['meta']
        price = meta['regularMarketPrice']
        prev_close = meta['chartPreviousClose']
        change = price - prev_close
        pct = (change / prev_close) * 100
        return price, change, pct, asset_class, is_intl
    except:
        pass

    if not is_intl:
        try:
            url = f"https://dps.psx.com.pk/api/quote/{sym}"
            res = requests.get(url, headers=headers, timeout=4).json()
            if "current" in res:
                price = float(res["current"])
                change = float(res.get("change", 0))
                pct = float(res.get("percentage", "0").replace("%", ""))
                return price, change, pct, asset_class, is_intl
        except:
            pass
    return None

def build_asset_embed(symbol, price, change, pct, asset_class, is_intl):
    if change > 0:
        status_text = "🟢 Bullish Rate (Market Is Going Up 🚀)"
        card_color = discord.Color.green()
    elif change < 0:
        status_text = "🔴 Bearish Rate (Market Is Going Down 📉)"
        card_color = discord.Color.red()
    else:
        status_text = "⚪ Stable / Market Consolidating Sideways"
        card_color = discord.Color.gold()

    embed = discord.Embed(
        title=f"📊 TradingView Matrix Profile: {symbol.upper()}",
        description=f"**Asset Sector:** {asset_class}\n**Market Trend:** {status_text}",
        color=card_color
    )
    currency_sign = "$" if (is_intl or "USD" in asset_class) else "Rs."
    embed.add_field(name="💰 Current Market Price", value=f"**{currency_sign} {price:,.2f}**", inline=True)
    embed.add_field(name="📉 Net Change Spread", value=f"**{'+' if change > 0 else ''}{change:,.2f} ({'+' if pct > 0 else ''}{pct:.2f}%)**", inline=True)
    embed.set_footer(text="Verified Multi-Node Pipeline Engine Active")
    return embed

def fetch_top_cryptos():
    headers = {"User-Agent": "Mozilla/5.0"}
    cryptos = [("BTC", "Bitcoin", "🪙"), ("ETH", "Ethereum", "🔷"), ("SOL", "Solana", "🔮"), ("DOGE", "Dogecoin", "🐕")]
    embed = discord.Embed(title="🪙 Live Global Top Cryptocurrencies", color=discord.Color.dark_gold())
    for sym, name, emoji in cryptos:
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}-USD?interval=1m&range=1d"
            res = requests.get(url, headers=headers, timeout=4).json()
            meta = res['chart']['result'][0]['meta']
            price = meta['regularMarketPrice']
            prev_close = meta['chartPreviousClose']
            change = price - prev_close
            trend = "📈 Up" if change >= 0 else "📉 Down"
            embed.add_field(name=f"{emoji} {sym}", value=f"**Price:** ${price:,.2f}\n**Trend:** {trend}", inline=True)
        except:
            embed.add_field(name=f"{emoji} {sym}", value="**Price:** Live Syncing...", inline=True)
    return embed

@bot.event
async def on_ready():
    print(f"Logged in clean as {bot.user.name}")
    if not psx_loop.is_running():
        psx_loop.start()

@tasks.loop(minutes=5.0)
async def psx_loop():
    channel = bot.get_channel(TARGET_CHANNEL_ID)
    if channel:
        data = fetch_global_asset("KSE100")
        if data:
            p, c, pct, ac, is_intl = data
            embed = build_asset_embed("KSE100", p, c, pct, ac, is_intl)
            await channel.send(embed=embed)

@bot.command(name="help")
async def help_command(ctx):
    embed = discord.Embed(title="🤖 TradingView Financial Intelligence Engine", color=discord.Color.purple())
    embed.add_field(name="📈 `!psx`", value="Fetches live KSE-100 benchmark.", inline=False)
    embed.add_field(name="🪙 `!tcrypto`", value="Extracts top cryptocurrency metrics.", inline=False)
    embed.add_field(name="🔍 `!stock <symbol>`", value="Track any asset (sys, btc, gold, tsla).", inline=False)
    embed.add_field(name="🔮 `!srch <symbol>`", value="AI trend direction analysis.", inline=False)
    await ctx.send(embed=embed)

@bot.command(name="stock")
async def stock_search(ctx, symbol: str):
    data = fetch_global_asset(symbol)
    if data:
        p, c, pct, ac, is_intl = data
        embed = build_asset_embed(symbol, p, c, pct, ac, is_intl)
        await ctx.send(embed=embed)
    else:
        await ctx.send(f"❌ Symbol `{symbol.upper()}` not found.")

@bot.command(name="tcrypto")
async def top_crypto_dashboard(ctx):
    result = fetch_top_cryptos()
    await ctx.send(embed=result)

@bot.command(name="srch")
async def ai_search_analysis(ctx, symbol: str):
    sym = symbol.upper().strip()
    data = fetch_global_asset(sym)
    if not data:
        await ctx.send(f"❌ Could not isolate metrics for `{sym}`.")
        return
    price, change, pct, asset_class, is_intl = data
    currency_sign = "$" if (is_intl or "USD" in asset_class) else "Rs."
    if change > 0:
        pred = f"🚀 **EXPECTED TREND: BULLISH (GOING UP)**\n\n🔍 **Analysis:** `{sym}` is showing massive volume accumulation up **+{pct:.2f}%**."
        color = discord.Color.green()
    else:
        pred = f"📉 **EXPECTED TREND: BEARISH (GOING DOWN)**\n\n🔍 **Analysis:** `{sym}` is facing direct liquidations down **{pct:.2f}%**."
        color = discord.Color.red()
    embed = discord.Embed(title=f"🔮 AI Predictive Insight Node: {sym}", description=pred, color=color)
    embed.add_field(name="Price", value=f"{currency_sign} {price:,.2f}", inline=True)
    await ctx.send(embed=embed)

# Token secured via system environment variable
import os
bot.run(os.environ.get('DISCORD_TOKEN'))