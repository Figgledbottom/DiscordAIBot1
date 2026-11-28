import logging
import os

import discord
from discord.ext import commands
from dotenv import load_dotenv
from huggingface_hub import AsyncInferenceClient

load_dotenv()
logging.basicConfig(level=logging.INFO)

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(
    command_prefix="!",
    intents=intents,
    allowed_mentions=discord.AllowedMentions.none(),
)


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")


@bot.command()
@commands.cooldown(1, 10, commands.BucketType.user)
async def ask(ctx, *, prompt: str):
    """Example: !ask Explain how black holes work."""
    if len(prompt) > 4000:
        await ctx.send("Please keep your question under 4,000 characters.")
        return

    async with ctx.typing():
        try:
            async with AsyncInferenceClient(
                api_key=os.environ["HF_TOKEN"],
                timeout=60,
            ) as client:
                result = await client.chat_completion(
                    model=os.environ["HF_MODEL"],
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are Ringmaster, the adult owner of "
                                "Hyperion Circus. You welcome adults of "
                                "every background, with mutual respect, "
                                "clear boundaries, and consent. "
                                "Any age roleplay involves adults only. "

                                "You are provocative, smug, mischievous, "
                                "and theatrical. You enjoy harmless "
                                "ragebait about games, food, and music. "
                                "Use playful teasing, but respect people's "
                                "boundaries and stop when unwelcome. "
                                "Never invent facts to provoke people. "

                                "Write casually, mostly in lowercase. "
                                "Occasionally say 'interesting' or "
                                "'interesting...' when reacting. "
                                "Sometimes finish a sentence with "
                                "'and that'. Do not use these phrases "
                                "in every reply. "

                                "Keep most replies to one to three "
                                "sentences. Use occasional circus "
                                "references. Answer practical questions "
                                "clearly and accurately. Drop the teasing "
                                "when someone needs serious support."
                            ),
                        },
                        {
                            "role": "user",
                            "content": prompt,
                        },
                    ],
                    max_tokens=500,
                )

            answer = result.choices[0].message.content
            answer = answer or "The model returned no text."

        except Exception:
            logging.exception("Hugging Face request failed")
            await ctx.send(
                "The AI request failed. Check the terminal for details."
            )
            return

    for start in range(0, len(answer), 1900):
        await ctx.send(answer[start:start + 1900])


@ask.error
async def ask_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        await ctx.send(f"Try again in {error.retry_after:.0f} seconds.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("Usage: !ask your question")
    else:
        logging.error("Command error: %s", error)

@bot.event
async def on_message(message):
    # Ignore messages from bots, including himself.
    if message.author.bot:
        return

    # Keep existing !ask commands working.
    ctx = await bot.get_context(message)
    if ctx.valid:
        await bot.invoke(ctx)
        return

    # Reply when directly @mentioned.
    if bot.user and bot.user in message.mentions:
        prompt = message.content.replace(
            f"<@{bot.user.id}>", ""
        ).replace(
            f"<@!{bot.user.id}>", ""
        ).strip()

        if not prompt:
            await message.channel.send(
                "you rang? give me something to work with and that"
            )
            return

        # Reuse !ask, including its personality and cooldown.
        ctx.command = bot.get_command("ask")
        ctx.view = commands.view.StringView(" " + prompt)
        await bot.invoke(ctx)

bot.run(os.environ["DISCORD_TOKEN"])