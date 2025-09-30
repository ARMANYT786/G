import logging
import json
import requests
import asyncio
import string
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, Bot
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackContext, CallbackQueryHandler

# --- ⚙️ CONFIGURATION ---
BOT_TOKEN = "7998422271:AAEskpsyTnrlW-wBxCIeRjNPXghemImu2-Y"
ADMIN_IDS = [6222987321]
SUPPORT_USER_ID =6222987321
CHANNEL_URL = "https://botmakinglink "
CHANNEL_ID = -1002722082706  # Your correct channel ID

PHONE_API_ENDPOINT = "botmakinginfoapi{num}"
VEHICLE_API_ENDPOINT = "gaadiwala aaya ghar se kachra nikal{num}"
UPI_API_ENDPOINT = "wahi api jisse upi ka data milega {upi_id}"
IFSC_API_ENDPOINT = "pyaar nahi karna jahaan sara kehta hai {ifsc}"
ADHAR_API_ENDPOINT = "adhaar card gov ne launch kiya thaa {num}"

USER_DATA_FILE = "users.json"
REDEEM_CODES_FILE = "redeem_codes.json"

INITIAL_CREDITS = 2
REFERRAL_CREDITS = 2
SEARCH_COST = 1

# --- Logging ---
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Data Management ---
def load_user_data():
    try:
        with open(USER_DATA_FILE, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_user_data(data):
    with open(USER_DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def load_redeem_codes():
    try:
        with open(REDEEM_CODES_FILE, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_redeem_codes(data):
    with open(REDEEM_CODES_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def generate_random_code(length=8):
    characters = string.ascii_uppercase + string.digits
    return ''.join(random.choice(characters) for _ in range(length))

# --- Channel Membership Check ---
async def check_channel_membership(user_id: int, bot: Bot) -> bool:
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        return member.status in ['member', 'creator', 'administrator']
    except Exception as e:
        logger.error(f"Error checking channel membership for user {user_id}: {e}")
        return False

# --- Command Handlers ---
async def start(update: Update, context: CallbackContext) -> None:
    user = update.effective_user
    user_id_str = str(user.id)
    user_data = load_user_data()

    if user_id_str not in user_data:
        user_data[user_id_str] = {"credits": INITIAL_CREDITS, "referred_by": None}
        welcome_message = f"🎉 ᴡᴇʟᴄᴏᴍᴇ ᴛᴏ ᴍʏɴᴋ ᴏsɪɴᴛ ʙᴏᴛ\n\nYou have been given **{INITIAL_CREDITS} free credits** to start."
        if context.args and len(context.args) > 0:
            referrer_id = context.args[0]
            if referrer_id.isdigit() and referrer_id in user_data and referrer_id != user_id_str:
                user_data[user_id_str]["referred_by"] = referrer_id
                user_data[referrer_id]["credits"] += REFERRAL_CREDITS
                welcome_message += f"\nThanks for joining via a referral!"
                try:
                    await context.bot.send_message(
                        chat_id=int(referrer_id),
                        text=f"✅ User {user.first_name} joined using your link. You've earned **{REFERRAL_CREDITS} credits**!",
                        parse_mode='Markdown'
                    )
                except Exception as e:
                    logger.warning(f"Could not notify referrer {referrer_id}: {e}")
        save_user_data(user_data)
        await update.message.reply_text(welcome_message, parse_mode='Markdown')
    
    await show_main_menu(update, context, "")

async def show_main_menu(update: Update, context: CallbackContext, message: str) -> None:
    user = update.effective_user
    is_member = await check_channel_membership(user.id, context.bot)

    if is_member:
        keyboard = [
            [
                InlineKeyboardButton("Phone 📱", callback_data='search_phone'),
                InlineKeyboardButton("UPI 💸", callback_data='search_upi'),
                InlineKeyboardButton("Vehicle 🚗", callback_data='search_vehicle')
            ],
            [
                InlineKeyboardButton("Aadhar 🆔", callback_data='search_aadhar'),
                InlineKeyboardButton("IFSC 🏦", callback_data='search_ifsc'),
                InlineKeyboardButton("Check Credit 💰", callback_data='check_credit')
            ],
            [
                InlineKeyboardButton("Get Referral Link 🔗", callback_data='get_referral'),
                InlineKeyboardButton("Support 👨‍💻", callback_data='support')
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        main_menu_text = f"✅ You are a member! Please select a search type from the menu below."
        
        if update.callback_query:
            await update.callback_query.edit_message_text(text=main_menu_text, reply_markup=reply_markup, parse_mode='Markdown')
        else:
            await update.message.reply_text(main_menu_text, reply_markup=reply_markup, parse_mode='Markdown')
            
    else:
        keyboard = [
            [InlineKeyboardButton("Join Channel 📢", url=CHANNEL_URL)],
            [InlineKeyboardButton("Check Status ✅", callback_data='check_status')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        force_join_text = f"🔐 To use this bot, you must join our channel first. Click the button below to join and then click 'Check Status'.\n\n{message}"
        
        if update.callback_query:
            await update.callback_query.edit_message_text(text=force_join_text, reply_markup=reply_markup, parse_mode='Markdown')
        else:
            await update.message.reply_text(force_join_text, reply_markup=reply_markup, parse_mode='Markdown')

async def button_handler(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    user_id_str = str(user_id)
    user_data = load_user_data()
    
    is_member = await check_channel_membership(user_id, context.bot)
    
    if query.data == 'check_status':
        if is_member:
            welcome_message = f"🎉 Welcome, {query.from_user.first_name}!"
            await query.edit_message_text(text=f"✅ You are now a member! Please use /start to access the main menu.", parse_mode='Markdown')
        else:
            await query.edit_message_text(text="❌ You have not joined the channel yet. Please join and try again.", reply_markup=query.message.reply_markup)
        return

    if not is_member:
        await query.edit_message_text(text="❌ You must join our channel to use the search features. Please click 'Join Channel' first.", reply_markup=query.message.reply_markup)
        return

    if query.data == 'search_phone':
        context.user_data['state'] = 'awaiting_phone'
        await query.message.reply_text("➡️ Please send me the 10-digit mobile number.")
    elif query.data == 'search_upi':
        context.user_data['state'] = 'awaiting_upi'
        await query.message.reply_text("➡️ Please send me the UPI ID (e.g., 8733896886@ybl).")
    elif query.data == 'search_vehicle':
        context.user_data['state'] = 'awaiting_vehicle'
        await query.message.reply_text("➡️ Please send me the vehicle registration number (e.g., JK05F1806).")
    elif query.data == 'search_ifsc':
        context.user_data['state'] = 'awaiting_ifsc'
        await query.message.reply_text("➡️ Please send me the IFSC code (e.g., SBIN0005923).")
    elif query.data == 'search_aadhar':
        context.user_data['state'] = 'awaiting_aadhar'
        await query.message.reply_text("➡️ Please send me the 12-digit Aadhar card number.")
    elif query.data == 'check_credit':
        credits = user_data.get(user_id_str, {}).get('credits', 0)
        credit_text = f"💰 You have **{credits}** credits."
        if user_id in ADMIN_IDS:
             credit_text = "👑 As an admin, you have **unlimited** credits."
        await query.message.reply_text(credit_text, parse_mode='Markdown')
    elif query.data == 'get_referral':
        bot_username = (await context.bot.get_me()).username
        referral_link = f"https://t.me/{bot_username}?start={user_id}"
        message_text = (f"🔗 **Your Referral Link**\n\n`{referral_link}`\n\n"
                      f"Share this link. For every new user who starts the bot, you get **{REFERRAL_CREDITS} credits**! 🚀")
        await query.message.reply_text(message_text, parse_mode='Markdown')
    elif query.data == 'support':
        support_text = "Click the button below to contact the admin directly."
        keyboard = [[InlineKeyboardButton("Contact Admin 👨‍💻", url=f"tg://user?id={SUPPORT_USER_ID}")]]
        await query.message.reply_text(support_text, reply_markup=InlineKeyboardMarkup(keyboard))
        
async def handle_message(update: Update, context: CallbackContext) -> None:
    user = update.effective_user
    user_id_str = str(user.id)
    
    user_data = load_user_data()

    is_member = await check_channel_membership(user.id, context.bot)
    if not is_member and user.id not in ADMIN_IDS:
        await update.message.reply_text("❌ You must join our channel to use the search features. Please click /start to get the link.", parse_mode='Markdown')
        return

    if user_id_str not in user_data:
        user_data[user_id_str] = {"credits": INITIAL_CREDITS, "referred_by": None}
        save_user_data(user_data)
        await update.message.reply_text("✅ You have been registered. Please try your search again!", parse_mode='Markdown')
        return
    
    is_admin = user.id in ADMIN_IDS
    state = context.user_data.get('state')
    
    if state in ['awaiting_phone', 'awaiting_upi', 'awaiting_vehicle', 'awaiting_ifsc', 'awaiting_aadhar'] and not is_admin and user_data[user_id_str].get("credits", 0) < SEARCH_COST:
        await update.message.reply_text(f"❌ **Out of Credits!**\nEach search costs {SEARCH_COST} credit. Refer friends or contact support to get more.", parse_mode='Markdown')
        return

    if state == 'awaiting_phone':
        await perform_phone_lookup(update, context)
    elif state == 'awaiting_upi':
        await perform_upi_lookup(update, context)
    elif state == 'awaiting_vehicle':
        await perform_vehicle_lookup(update, context)
    elif state == 'awaiting_ifsc':
        await perform_ifsc_lookup(update, context)
    elif state == 'awaiting_aadhar':
        await perform_aadhar_lookup(update, context)
    else:
        await update.message.reply_text("🤔 Please select an option from the /start menu first.")

    if 'state' in context.user_data:
        del context.user_data['state']

# --- Other functions ---
async def broadcast(update: Update, context: CallbackContext) -> None:
    user = update.effective_user
    if user.id not in ADMIN_IDS:
        await update.message.reply_text("❌ You are not authorized to use this command.")
        return
    
    if not context.args:
        await update.message.reply_text("Please provide a message to broadcast. Usage: `/broadcast <your message>`", parse_mode='Markdown')
        return

    message_to_send = " ".join(context.args)
    user_data = load_user_data()
    user_ids = list(user_data.keys())
    
    sent_count = 0
    await update.message.reply_text(f"📢 Starting broadcast to {len(user_ids)} users...")

    for user_id in user_ids:
        try:
            await context.bot.send_message(
                chat_id=int(user_id),
                text=message_to_send,
                parse_mode='Markdown'
            )
            sent_count += 1
            await asyncio.sleep(0.1)
        except Exception as e:
            logger.warning(f"Could not send broadcast to user {user_id}: {e}")
            
    await update.message.reply_text(f"✅ Broadcast finished. Sent message to {sent_count} users.")

async def add_credit(update: Update, context: CallbackContext) -> None:
    user = update.effective_user
    if user.id not in ADMIN_IDS:
        await update.message.reply_text("❌ You are not authorized to use this command.")
        return

    if len(context.args) < 2:
        await update.message.reply_text("Usage: `/add_credit <user_id> <amount>`", parse_mode='Markdown')
        return

    try:
        target_user_id = context.args[0]
        amount_to_add = int(context.args[1])
    except (ValueError, IndexError):
        await update.message.reply_text("Invalid input. User ID and amount must be numbers.")
        return

    user_data = load_user_data()

    if target_user_id not in user_data:
        await update.message.reply_text(f"❌ User with ID `{target_user_id}` not found in the database.", parse_mode='Markdown')
        return
    
    user_data[target_user_id]["credits"] += amount_to_add
    save_user_data(user_data)

    await update.message.reply_text(f"✅ Successfully added **{amount_to_add} credits** to user `{target_user_id}`.", parse_mode='Markdown')

    try:
        await context.bot.send_message(
            chat_id=int(target_user_id),
            text=f"🎉 **{amount_to_add} credits** have been added to your account by an admin! Your new balance is **{user_data[target_user_id]['credits']}**.",
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.warning(f"Could not notify user {target_user_id}: {e}")

async def gen_code(update: Update, context: CallbackContext) -> None:
    user_id = update.effective_user.id
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("❌ You are not authorized to use this command.")
        return

    if len(context.args) < 2:
        await update.message.reply_text("Usage: /gen_code <credits> <count>")
        return

    try:
        credits_to_add = int(context.args[0])
        count = int(context.args[1])
    except (ValueError, IndexError):
        await update.message.reply_text("Invalid input. Credits and count must be numbers.")
        return

    redeem_codes = load_redeem_codes()
    generated_codes = []
    for _ in range(count):
        code = generate_random_code()
        while code in redeem_codes:
            code = generate_random_code()
        
        redeem_codes[code] = {"credits": credits_to_add, "used_by": None}
        generated_codes.append(code)

    save_redeem_codes(redeem_codes)

    codes_text = "\n".join(generated_codes)
    await update.message.reply_text(f"✅ Generated {count} codes with {credits_to_add} credits each:\n\n`{codes_text}`", parse_mode='Markdown')

async def redeem(update: Update, context: CallbackContext) -> None:
    user_id = str(update.effective_user.id)
    
    if not context.args or len(context.args) < 1:
        await update.message.reply_text("Please enter a code to redeem. Usage: /redeem <your_code>")
        return
    
    user_code = context.args[0].upper()
    redeem_codes = load_redeem_codes()
    user_data = load_user_data()

    if user_code not in redeem_codes:
        await update.message.reply_text("❌ Invalid redeem code.")
        return

    if redeem_codes[user_code]["used_by"] is not None:
        await update.message.reply_text("❌ This redeem code has already been used.")
        return

    credits_to_add = redeem_codes[user_code]["credits"]

    if user_id not in user_data:
        user_data[user_id] = {"credits": INITIAL_CREDITS, "referred_by": None}

    user_data[user_id]["credits"] += credits_to_add
    redeem_codes[user_code]["used_by"] = user_id
    
    save_user_data(user_data)
    save_redeem_codes(redeem_codes)

    await update.message.reply_text(f"🎉 **Success!** You have redeemed the code and received **{credits_to_add} credits**.", parse_mode='Markdown')

async def perform_phone_lookup(update: Update, context: CallbackContext) -> None:
    user = update.effective_user
    user_id_str = str(user.id)
    phone_number = update.message.text.strip()

    if not (phone_number.isdigit() and len(phone_number) == 10):
        await update.message.reply_text("❌ **Invalid Input**\nPlease send a valid 10-digit mobile number.", parse_mode='Markdown')
        return

    sent_message = await update.message.reply_text(f"Searching for mobile: `{phone_number}`...", parse_mode='Markdown')
    try:
        response = requests.get(PHONE_API_ENDPOINT.format(num=phone_number), timeout=15)
        response.raise_for_status()
        data = response.json()

        if isinstance(data, dict) and 'data' in data and isinstance(data['data'], list) and len(data['data']) > 0:
            results_list = data['data']
            user_data = load_user_data()
            is_admin = user.id in ADMIN_IDS
            if not is_admin:
                user_data[user_id_str]["credits"] -= SEARCH_COST
                save_user_data(user_data)

            result_text = f"📱 **Mobile Search Results** ({len(results_list)} found)\n\n"
            for i, info in enumerate(results_list, 1):
                result_text += (f"--- **Result {i}** ---\n"
                                f"👤 **Name**: {info.get('name', 'N/A')}\n"
                                f"👨‍👦 **Father's Name**: {info.get('father_name', 'N/A')}\n"
                                f"🏠 **Address**: {info.get('address', 'N/A')}\n"
                                f"📞 **Mobile**: {info.get('mobile', 'N/A')}\n"
                                f"🆔 **Aadhaar**: `{info.get('id_number', 'N/A')}`\n\n")

            credits_left = user_data[user_id_str]['credits'] if not is_admin else "Unlimited"
            result_text += f"💳 Credits Left: **{credits_left}**"
            await sent_message.edit_text(result_text, parse_mode='Markdown')
        else:
            await sent_message.edit_text("🤷 No details found for this number.")
    except Exception as e:
        logger.error(f"Phone lookup error: {e}")
        await sent_message.edit_text("⚠️ An error occurred. Please try again later.")

async def perform_upi_lookup(update: Update, context: CallbackContext) -> None:
    user = update.effective_user
    user_id_str = str(user.id)
    upi_id = update.message.text.strip()

    sent_message = await update.message.reply_text(f"Searching for UPI ID: `{upi_id}`...", parse_mode='Markdown')
    try:
        response = requests.get(UPI_API_ENDPOINT.format(num=upi_id), timeout=15)
        response.raise_for_status()
        data = response.json()
        
        if data and "error" not in data:
            user_data = load_user_data()
            is_admin = user.id in ADMIN_IDS
            if not is_admin:
                user_data[user_id_str]["credits"] -= SEARCH_COST
                save_user_data(user_data)
            
            json_output = json.dumps(data, indent=4, ensure_ascii=False)
            
            result_text = "💸 **UPI Search Results**\n\n"
            result_text += f"```json\n{json_output}\n```"
            
            credits_left = user_data[user_id_str]['credits'] if not is_admin else "Unlimited"
            result_text += f"\n💳 Credits Left: **{credits_left}**"
            
            await sent_message.edit_text(result_text, parse_mode='Markdown')
        else:
            await sent_message.edit_text("🤷 No details found for this UPI ID.")
            
    except requests.exceptions.RequestException as e:
        logger.error(f"UPI lookup request error: {e}")
        await sent_message.edit_text("⚠️ An error occurred. Please try again later.")

async def perform_vehicle_lookup(update: Update, context: CallbackContext) -> None:
    user = update.effective_user
    user_id_str = str(user.id)
    vehicle_num = update.message.text.strip().replace(" ", "")

    sent_message = await update.message.reply_text(f"Searching for vehicle: `{vehicle_num}`...", parse_mode='Markdown')
    try:
        response = requests.get(VEHICLE_API_ENDPOINT.format(num=vehicle_num), timeout=15)
        response.raise_for_status()
        data = response.json()

        if data and "error" not in data:
            user_data = load_user_data()
            is_admin = user.id in ADMIN_IDS
            if not is_admin:
                user_data[user_id_str]["credits"] -= SEARCH_COST
                save_user_data(user_data)
            
            json_output = json.dumps(data, indent=4, ensure_ascii=False)

            result_text = "🚗 **Vehicle Search Results**\n\n"
            result_text += f"```json\n{json_output}\n```"
            
            credits_left = user_data[user_id_str]['credits'] if not is_admin else "Unlimited"
            result_text += f"\n💳 Credits Left: **{credits_left}**"

            await sent_message.edit_text(result_text, parse_mode='Markdown')
        else:
            await sent_message.edit_text("🤷 No details found for this vehicle number.")
            
    except requests.exceptions.RequestException as e:
        logger.error(f"Vehicle lookup request error: {e}")
        await sent_message.edit_text("⚠️ An error occurred. Please try again later.")
    except Exception as e:
        logger.error(f"Vehicle lookup error: {e}")
        await sent_message.edit_text("⚠️ An unexpected error occurred. Please try again later.")

async def perform_ifsc_lookup(update: Update, context: CallbackContext) -> None:
    user = update.effective_user
    user_id_str = str(user.id)
    ifsc_code = update.message.text.strip().upper()

    sent_message = await update.message.reply_text(f"Searching for IFSC: `{ifsc_code}`...", parse_mode='Markdown')
    try:
        response = requests.get(IFSC_API_ENDPOINT.format(ifsc=ifsc_code), timeout=15)
        response.raise_for_status()
        data = response.json()
        
        if data and data.get("BANK"):
            user_data = load_user_data()
            is_admin = user.id in ADMIN_IDS
            if not is_admin:
                user_data[user_id_str]["credits"] -= SEARCH_COST
                save_user_data(user_data)

            json_output = json.dumps(data, indent=4, ensure_ascii=False)
            
            result_text = "🏦 **IFSC Search Results**\n\n"
            result_text += f"```json\n{json_output}\n```"

            credits_left = user_data[user_id_str]['credits'] if not is_admin else "Unlimited"
            result_text += f"\n💳 Credits Left: **{credits_left}**"
            
            await sent_message.edit_text(result_text, parse_mode='Markdown')
        else:
            await sent_message.edit_text("🤷 No details found for this IFSC code.")
            
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            await sent_message.edit_text("🤷 No details found for this IFSC code.")
        else:
            logger.error(f"IFSC lookup HTTP error: {e}")
            await sent_message.edit_text("⚠️ An error occurred. Please try again later.")
    except requests.exceptions.RequestException as e:
        logger.error(f"IFSC lookup request error: {e}")
        await sent_message.edit_text("⚠️ An error occurred. Please try again later.")

async def perform_aadhar_lookup(update: Update, context: CallbackContext) -> None:
    user = update.effective_user
    user_id_str = str(user.id)
    aadhar_num = update.message.text.strip()

    if not (aadhar_num.isdigit() and len(aadhar_num) == 12):
        await update.message.reply_text("❌ **Invalid Input**\nPlease send a valid 12-digit Aadhar number.", parse_mode='Markdown')
        return

    sent_message = await update.message.reply_text(f"Searching for Aadhar: `{aadhar_num}`...", parse_mode='Markdown')
    try:
        user_data = load_user_data()
        is_admin = user.id in ADMIN_IDS

        if not is_admin:
            user_data[user_id_str]["credits"] -= SEARCH_COST
            save_user_data(user_data)

        response = requests.get(ADHAR_API_ENDPOINT.format(num=aadhar_num), timeout=15)
        response.raise_for_status()
        api_data = response.json()

        if api_data and "error" not in api_data:
            result_text = "🆔 **Aadhar Card Search Results**\n\n"
            
            results_list = api_data.get('data', [])
            if not results_list and isinstance(api_data, dict):
                results_list = [api_data]
            
            if results_list:
                for i, info in enumerate(results_list, 1):
                    result_text += f"--- **Result {i}** ---\n"
                    
                    # Using .get() with a default value to prevent errors
                    result_text += f"👤 **Name**: {info.get('name', 'N/A')}\n"
                    result_text += f"👨‍👦 **Father's Name**: {info.get('fathername', 'N/A')}\n"
                    result_text += f"🏠 **Address**: {info.get('address', 'N/A')}\n"
                    result_text += f"📞 **Mobile**: {info.get('mobile', 'N/A')}\n"
                    result_text += f"🆔 **Aadhaar**: `{info.get('id', 'N/A')}`\n"
                    result_text += f"✉️ **Email**: {info.get('email', 'N/A')}\n"
                    result_text += f"⚧️ **Gender**: {info.get('gender', 'N/A')}\n"
                    result_text += f"🎂 **Date of Birth**: {info.get('dateofbirth', 'N/A')}\n\n"
            else:
                result_text = "🤷 No details found for this Aadhar number."

            credits_left = user_data[user_id_str]['credits'] if not is_admin else "Unlimited"
            result_text += f"💳 Credits Left: **{credits_left}**"
            
            await sent_message.edit_text(result_text, parse_mode='Markdown')
        else:
            await sent_message.edit_text("🤷 No details found for this Aadhar number.")

    except requests.exceptions.RequestException as e:
        logger.error(f"Aadhar lookup request error: {e}")
        await sent_message.edit_text("⚠️ An error occurred. Please try again later.")
    except Exception as e:
        logger.error(f"Aadhar lookup error: {e}")
        await sent_message.edit_text("⚠️ An unexpected error occurred. Please try again later.")

def main() -> None:
    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("broadcast", broadcast))
    application.add_handler(CommandHandler("add_credit", add_credit))
    application.add_handler(CommandHandler("gen_code", gen_code))
    application.add_handler(CommandHandler("redeem", redeem))
    
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    application.run_polling()

if __name__ == '__main__':
    main()
