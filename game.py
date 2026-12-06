import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import NamedTuple

IN_BROWSER = sys.platform == "emscripten"  # Running under Pyodide in a browser; otherwise this is the desktop version
if IN_BROWSER:
    import js
    from pyodide.ffi import to_js
    from pyodide.ffi.wrappers import clear_timeout, set_timeout
else:
    import tkinter as tk
    from tkinter import font as tkfont
    from PIL import Image, ImageChops, ImageTk

# =====================================================================
# 0. SETTINGS - edit these (web settings live in index.html)
# =====================================================================

BASE_DIR = None if IN_BROWSER else Path(__file__).resolve().parent
ASSET_DIR = None if IN_BROWSER else BASE_DIR / "assets"     # Desktop: icon.png, spacer.png, backgrounds/<theme>.png (incl. default.png and shader.png)
SAVE_FILE = None if IN_BROWSER else BASE_DIR / "saves.txt"  # Desktop
AUTO_INTERVAL_MS = 1500                # Starting time between automation presses
AUTO_INTERVAL_RANGE = (100, 5000, 100)  # Settings slider: min, max, step (ms)

# =====================================================================
# 1. GAME DATA & CONFIGURATION
# =====================================================================

def V(n, *arrows): return (arrows, n)

class MedalDef(NamedTuple):
    medal_id: str
    at: tuple    # Bronze: value that unlocks it. Silver: value the game jumps to when bought.
    title: str
    desc: str
    name: str = ""  # Bronze: name shown for numbers at or above `at`
    text: str = ""  # Silver: milestone text
class AchievementDef(NamedTuple):
    target: tuple  # Collected when the value hits this exactly; missed once it's passed
    before_medal: str
    hint: str
    title: str
    desc: str
    number_name: str
    bg_label: str
    bg_file: str
class Theme(NamedTuple):
    bg: str
    fg: str
    frame: str
    font: str

INTRO_TEXT = "\n\n".join(["Hello, and welcome to Road Towards Infinity! This is a clicker game about exploring progressively bigger and bigger numbers...", "For now, you can only work with addition - but this is only the beginning! For now, click the button with the zero on it to start counting up to 10. Once you reach ten, the tens place will unlock, allowing you to add ten at a time. Digits will be unlocked like so until you reach ten billion - your first objective.", "Use the medals tab to track your progress. Use the settings screen to adjust choice of background, manage save states, or change the background theme.", "Themes can be unlocked via achievements, which are typically optional bonus challenges - can you puzzle out what the hints refer to, before it's too late?", "Good luck!",])
FIRST_MILESTONE_TEXT = "\n\n".join(["Hello again!", "If you are seeing this, that means you have reached ten billion - congratulations!", "How many of the bonus achievements did you snag? If you missed one, that's okay - if you want it and/or want to 100% the game, you can just restart the row by clicking the 'Row 0' button.", "Now, you may have noticed that on the medals screen, you've been gaining something called Medal Points from when you collect Bronze Medals. You should now have ten - use them to purchase your very first Silver Medal, which will unlock the next stage of the game.", "But what is the next stage, you ask? Well, you may have noticed that it's gotten a bit tricky keeping track of the digits. To reach bigger numbers, we need more concise representations of those numbers.", "Enter exponents - now, the number is represented by a base (which will always be ten going forward) and something called an exponent. For now, think of the exponent as a count of how many digits the number has.", "Your next objective is to reach ten to the ten billion, also known as a trialogue.", "Be aware that you're going to get numbers far larger than you ever thought possible very quickly - good luck!",])
SECOND_MILESTONE_TEXT = "\n\n".join(["Hello, yet again!", "If you are seeing this, that means you have reached a trialogue - congratulations!", "Like before, if you missed an achievement and want it, you can click the relevant row button to go back for it. Consider the row buttons as like checkpoints.", "You should have ten medal points again, go ahead and purchase your second silver medal to unlock the next stage.", "Speaking of the next stage...", "Once again, it's gotten a bit tricky keeping track of the digits. To reach even bigger numbers, we need more concise representations of those numbers - again.", "Now, last time, we were able to represent the digits by counting them in an exponent. Can we do the same here?", "Well, as it turns out, yes! This results in something called a power tower, and that's what the next stage is all about. It's going to be a longer stage ahead, fair warning.", "There's also something important to note here: Putting something inside another instance of the same thing - in this case, an exponent in an exponent - is known as RECURSION. Recursion is going to be very very important to understand, going forward.", "To represent this, every once in a while, there may be a new button available on the game screen labeled 'Recurse!'. Press it to induce recursion - which for now, just creates a new level of power tower.", "Your next objective is to reach a power tower of ten tens, also known as a decker.", "Good luck!",])
THIRD_MILESTONE_TEXT = "\n\n".join(["Hello, once again!", "Since you are seeing this message, you've officially reached a decker - congratulations, you are now well beyond most numbers people care about!", "If it seems like this took longer than usual, don't worry, that's actually just the first two milestoes being quicker to come than usual!", "As always, be sure to purchase the next silver medal with your medal points to unlock the next stage.", "Now, what's gone wrong is that it has become difficult to keep track of how tall the power tower is.", "To fix this, we need new notation...", "In 1976, Donald Knuth introduced something known as up-arrow notation. Basically, 10^10^10 = 10^^3, 10^^10^^10 = 10^^^3, etc - that's the best way I can explain it.", "Worth noting that we're going to start going through multuple levels of operation quickly here - so don't be surprised if things feel completely abstract going forward!", "At this point, the Recurse button will now be used to consolidate up-arrows. To unlock a brand-new arrow count, you need two instances of your current highest arrow count at the end of the number - 10^^^10^^^10 becomes 10^^^^3, but 10^^^10 alone won't do. Once an arrow count is unlocked, one instance is enough - so 10^^^10 can then become 10^^^^2.", "Consolidating is optional up to eight instances of the same arrow count at the end of the number. At nine, you must press it to consolidate the arrows.", "The new goal is to reach 10^^^^^^^^^^10, or a tridecal. Then, we will begin on array notation itself.", "Good luck!",])
FOURTH_MILESTONE_TEXT = "\n\n".join(["Hello, again again!", "Since you are reading this, that means you've finally reached a tridecal - congratulations, you have officially completed the earlygame!", "And yes, it was supposed to take a while to get up here.", "You know the drill at this point, silver medal, 10 medal points, yada-yada.", "What's next from here is to represent how many arrows are in a row as a number - simply by counting them.", "However, that leads to a third number so far.", "Hence, the introduction of array notation - which would be the next stage.", "However, I haven't implemented that yet - sorry!", "I'll announce when the next stage is actually built, don't worry.", "For now, uh, you won! yay!"])

EXTRA_NAMES = [(V(10, 10), "Tridecal")]  # Named numbers that have no medal of their own
BRONZE_MEDALS = [
    MedalDef("0A", V(10), "Multiple digits?!?", "Wow! How many digits can there be?", "Ten (10)"),
    MedalDef("0B", V(100), "A Franklin", "CASH MONEYYY", "Hundred (100)"),
    MedalDef("0C", V(10**3), "Thou art so numerous thou art like sand", "By medieval standards, this was a lot of people.", "Thousand (1,000)"),
    MedalDef("0D", V(10**4), "Ben Franklin's Orchestra", "Ten grand can be called a band of Benjamins. Metal!", "Ten Thousand (10,000)"),
    MedalDef("0E", V(10**5), "Edge of Space", "The Karman Line is a hundred thousand Minecraft Blocks\nabove sea level!", "Hundred Thousand (100,000)"),
    MedalDef("0F", V(10**6), "Standard of Success", "If you have a million bucks, seriously, please retire - you don't\nneed more than that.", "Million (1,000,000)"),
    MedalDef("0G", V(10**7), "Even More Innumerable", "Ten million is a lot of people by today's standards. That's like,\none whole world-class city!", "Ten Million (10,000,000)"),
    MedalDef("0H", V(10**8), "Deep Space", "An astronomical unit - from the Earth to the Sun - is a little under 93 million miles...", "Hundred Million (100,000,000)"),
    MedalDef("0I", V(10**9), "Typical Gov't Spending", "A stealth bomber costs about this much - a single high-tech plane!!", "Billion (1,000,000,000)"),
    MedalDef("0J", V(10**10), "Having a Conversation", "I don't know why this is called a dialogue...", "Dialogue (10,000,000,000 AKA 10^10)"),
    MedalDef("1A", V(100, 1), "The Center of the Infosphere", "Did you know that Google, the world's most used\nsearchengine was named Google because a graduate\nstudentmis-spelled a googol?", "Googol (10^100)"),
    MedalDef("1B", V(500, 1), "Edge of Physics", "-ding is a modifier that multiples an exponent by five\n10^500 is estimated to be the size of the possibility space of String Theory.", "Googolding (10^500)"),
    MedalDef("1C", V(10**3, 1), "Now comes as a bell for fish!", "-chime is a modifier that multiples an exponent by ten.\n-bell is a modifier that multiples an exponent by 50.\nSince a guppyis a number defined to be 10^20, that makes a\nguppybell 10^1000.", "Googolchime (10^1,000)"),
    MedalDef("1D", V(10**4, 1), "Limit of Understanding", "-toll is a modifier that multiples an exponent by a hundred.\nA Googoltoll just so happens to be the largest\nnumber that Windows Calculator can handle!", "Googoltoll (10^10,000)"),
    MedalDef("1E", V(10**5, 1), "Incomprehensible to Humans", "-gong is a modifier that multiples an exponent by a\nthousand. This number was invented by accident by a\nfriend of Sbiis Saibian when they tried to define the Googolplex.", "Googolgong (10^100,000)"),
    MedalDef("1F", V(10**6, 1), "A Book Full of Zeros", "To write a million zeros would take a book 400 pages long\nwith 2500 zeroes on each page.", "Milliplexion (10^1,000,000)"),
    MedalDef("1G", V(10**7, 1), "What's a Goospolplex?", "A goospol is ten million. -plex is a modifier that raises ten\nto the power of the number prior to the -plex suffix.\nSo a goospolplex is ten raised to the power of ten million.", "Goospolplex (10^10,000,000)"),
    MedalDef("1H", V(10**8, 1), "Anyone want a smoke?", "-bong is a modifier that multiples an exponent by a million.\nConfusingly, this terminology has nothing to do with\na bong, which is a type of device used for herbal drugs like\ntobacco.", "Googolbong (10^100,000,000)"),
    MedalDef("1I", V(10**9, 1), "A Library Full of Zeros", "To write this number would take a thousand volumes filled\nwith zeros as per the specification mentioned by\nMedal 1F.", "Billipexion (10^1,000,000,000)"),
    MedalDef("1J", V(10**10, 1), "Three Way Conversation", "As per Medal 1G's definition of the -plex modifier, this\nnumber could be named a dialogueplex.", "Trialogue (10^10,000,000,000 AKA 10^10^10"),
    MedalDef("2A", V(100, 1, 1), "The Original Googolism", "Between 1920 and 1940, a googolplex was defined as\na '1 followed by writing zeros until you get tired.'\nIn 1940, it was formalized as one of the first ever googolisms as\n10^googol, or 10^10^100.", "Googolplex (10^10^100)"),
    MedalDef("2B", V(10**6, 1, 1), "Start of Class 4 Numbers", "On the googology wiki, numbers are grouped by size.\nClass 4 is one of the smallest sizes, starting at a\nmillionduplex.", "Millionduplex (10^10^10^6)"),
    MedalDef("2C", V(100, 1, 1, 1), "Operators: Deluxe Edition", "Do you need a shorter name for a googolplexplex?\nMaybe you think that -plex is an operator?\nLook no further, because today it is an operator! -plex is defined as\ntaking the number and using it as the exponent!", "Googolduplex (10^10^10^100)"),
    MedalDef("2D", V(10**6, 1, 1, 1), "Start of Class 5 Numbers", "If a number has something between a base number\nname and the -plex operator, that means that\nthe plex operator is repeated a certain number of times.", "Millitriplexion (10^10^10^10^6)"),
    MedalDef("2E", V(100, *[1] * 4), "Regarding Operator Counters", "For example, -du- indicates that the operator\napplies twice. So -duplex is the same as -plexplex.\nLikewise, -triplex is the same as -plexplexplex, since -tri- means\nthe operator is applied thrice.", "Googoltriplex (10^10^10^10^100)"),
    MedalDef("2F", V(100, *[1] * 5), "Tetration Level", "The Googolquadriplex is the first number in the\nTetration Level classification on the wiki. Tetration is\nthe next step up from exponentiation, just as exponents are the\nnext step up from multiplication.", "Googolquadriplex (10^10^10^10^10^100)"),
    MedalDef("2G", V(100, *[1] * 6), "Operator Counters, Continued", "-quadri- is an operator counter saying that\nthe operator applies four times. -quin- is an operator\ncounter that says the operator applies five times.", "Googolquinplex (10^10^10^10^10^10^100)"),
    MedalDef("2H", V(100, *[1] * 7), "Dodging Birds and Bees...", "-hexa- is an operator counter saying that the\noperator applies six times. The alternative for this\nwas -[CENSORED]ti-, which is not being used for... reasons.", "Googolhexaplex (10^10^10^10^10^10^10^100)"),
    MedalDef("2I", V(100, *[1] * 8), "The Origin of the Counters", "-hepta- or -septa- are operator counters saying\nthat the operator apples seven times. The\nsource for these counters is based off of Greek and Latin number\nmodifiers.", "Googolheptaplex (10^10^10^10^10^10^10^10^100)"),
    MedalDef("2J", V(10, *[1] * 9), "The Power Skyscraper", "A decker is likely called that because it is a decuple-decker\n- as in, a power tower of tens ten (decuple-)\ntens tall.", "Decker (10^10^10^10^10^10^10^10^10^10 AKA 10^^10)"),
    MedalDef("3A", V(100, 2), "Launching into True Googology!", "A giggol is the next major googol-like number.\nIt is a power tower of tens a hundred tens\ntall, which is best reperesented as 10^^100.", "Giggol (10^^100)"),
    MedalDef("3B", V(10, 3), "Le Fancie K", "There's a number known as a Fancy K. It is\n10^^10^^10^^10^^10^^10^^10^^10^^10^^10,\naka 10^^^10. ...but why is called a fancy K???", "Fancy K (10^^^10)"),
    MedalDef("3C", V(100, 3), "Regarding Names...", "A Gaggol is 10^^^100, or 10^^10^^10^^... ...^^10,\nwhere there's a hundred tens. Up here, names\nare very relevant for googology - a number almost doesn't exist in\ngoogology without a name!", "Gaggol (10^^^100)"),
    MedalDef("3E", V(100, 4), "Taxi Time I!", "The -taxi series of number has to do with\narrow-notation numbers where the last number\nends in a power of ten.", "Geegol (10^^^^100)"),
    MedalDef("3F", V(100, 5), "Names, names, names...", "A geegol and a gigol are the next two googol\nlike numbers in Jonathan Bower's system, or the fourth\nand fifth numbers total, if the Googol itself is the first one.", "Gigol (10^^^^^100)"),
    MedalDef("3G", V(100, 6), "Safety first!", "The sixth number in the series is the Goggol,\nnot to be confused with safety goggles.", "Goggol (10^^^^^^100)"),
    MedalDef("3H", V(100, 7), "The Funny Number", "The seventh number in the series is the Gagol.\nIt is also the last in this part of the series that Bowers named.", "Gagol (10^^^^^^^100)"),
    MedalDef("3I", V(100, 8), "More Googol Series", "Bowers is not the only person to name numbers\nin a series that starts with the googol. Many do too -\nincluding Googology wiki user Arsygo.", "Gocgol (10^^^^^^^^100)"),
    MedalDef("3J", V(100, 9), "The Complete List", "The list Arsygo made is actually tacked on the\nend of Bowers' list. A gocgol is 10^^^^^^^^100, while\na gengol is 10^^^^^^^^^100.", "Gengol (10^^^^^^^^^100)"),
    MedalDef("3K", V(10, 10), "Triple Decal Trouble!", "The Tridecal is 10^^^^^^^^^^10. For the sake\nof conciseness, this is the end of arrow notation...", "Tridecal (10^^^^^^^^^^10 AKA {10, 10, 10})")]
SILVER_MEDALS = [
    MedalDef("0Z", V(10, 1), "Next stop: Exponents", "Let's start counting how many digits we have!", text=FIRST_MILESTONE_TEXT),
    MedalDef("1Z", V(10, 1, 1), "Coming Up: Power Towers", "Now, it's time to nest exponents in one another!\nRecursion!", text=SECOND_MILESTONE_TEXT),
    MedalDef("2Z", V(10, 2), "Time to Start Counting Arrows", "Basic recursion of exponents has its limits. But\nwe need to go beyond - well beyond exponents..!", text=THIRD_MILESTONE_TEXT),
    MedalDef("3Z", V(10, 10), "Arrays await! (Coming soon)", "This is only the beginning. Soon, there will be\nmore to come...", text=FOURTH_MILESTONE_TEXT),]
ACHIEVEMENTS = [
    AchievementDef(V(69), "0B", "( ͡° ͜ʖ ͡°)", "*Catcalls*", '"My, you are quite handsome!"', "Sixty-Nine (69)", "NSFW Joke", "69"),
    AchievementDef(V(666), "0C", "What number do Christians most fear?", "The Mark of the Beast", "*Doom OST plays*", "Six Hundred and Sixty Six (666)", "Demonic", "666"),
    AchievementDef(V(1337), "0D", "Ar3 y0u a l33t g@mer?", "L33t Xp3rt", "Welc0me t0 th3 b1g le@gues, pl@yer!", "One Thousand, Three Hundred, and Thirty-Seven (1,337)", "L33t Sp33k", "hackorz"),
    AchievementDef(V(2763), "0D", "The Original Object Show's Favorite Number...", "CAKE AT STAKE!", "BFDI needs no introduction, considering how surprisingly big it is on the Internet even now...", "Two Thousand, Seven Hundred, and Sixty-Three (2,763)", "Dream Island", "bfdi"),
    AchievementDef(V(12345), "0E", "Stupid Luggage Combination", "Spaceballs, the combo!", "If you had to pick a combination for a lock, pick literally anything else than this!", "Twelve Thousand, Three Hundred and Forty-Five (12,345)", "Spaceballs", "spaceballs"),
    AchievementDef(V(262144), "0F", "The lever's long odds.", "I CAN'T STOP WINNING!", "A typical slot machine these days gives a one in 262,144 chance of winning.", "Two Hundred and Sixty Two Thousand and One Hundred and Fourty Four (262,144 to 1)", "JACKPOT", "money"),
    AchievementDef(V(7500000), "0G", "How long did The Answer take?", "Deep Cut on Life and the Universe", "Everyone knows about 42, but did you know it took that computer 7.5 million years to calculate?", "Seven Million and Five Hundred Thousand (7,500,000 yrs)", "Hitchhiker", "AttUQoLtUaE"),
    AchievementDef(V(92955807), "0H", "TO THE... sun?", "The Final Frontier", "These are the voyages...", "Ninety-Two Million, Nine Hundred and Fifty-Five Thousand, Eight Hundred and Seven (92,955,807)", "The Infinite Dark", "cosmos"),
    AchievementDef(V(299792458), "0I", "The ultimate speed is...", "v = c", "Nothing goes faster than light. Except the fabric of reality itself :/", "Two Hundred and Ninety-Nine Million, Seven Hundred and Ninety-Two Thousand, Four Hundred and Fifty-Eight (299,792,458 m/s)", "Massless Velocity", "light"),
    AchievementDef(V(8300678395), "0J", "Global Population Census", "The Total of Humanity", "Being Diverse Since the Stone Age!", "Eight Billion, Three Hundred Million, Six Hundred and Seventy-Eight Thousand, Three Hundred and Ninety-Five (8,300,678,395)", "Human Variety", "diversity"),
    AchievementDef(V(81, 1), "1A", "How much Universe is there?", "The Grand Total of Existence", "There are six times ten to the eighty fundamental particles in the observable universe.", "One Sesvigintillion (10^81)", "Universe", "particles"),
    AchievementDef(V(308, 1), "1B", "What's AD's most common limit?", "The Edge of Computability", "The largest a 64-bit floating point number can be is 2^1024, or 1.79*10^308. Beyond that limit, basic numerical compuations do not exist in most programming languages.", "One Hundred Uncentillion (10^308)", "Compute Limit", "binary"),
    AchievementDef(V(12431, 1), "1E", "How creative did Nintendo once let you be?", "MatPat's Retro Special", "The number of possible fun levels estimated to have been able to exist in Super Mario Maker was 10^12431. And no, Trimming the Herbs doesn't count!", "Marioplex (10^12,431)", "[ERROR: NINTENDO]", "dmca"),
    AchievementDef(V(206545, 1), "1F", "Riddle of the Sun's Grazers", "Fun fact: Archimedes fantasized about ranching!", "In the mid-3rd century BCE, Archimedes wrote a 44 line poem asking a mathematical question involving cattle. It turns out that the answer, calculated over two thousand years later, was a grand total of 7.76*10^206544 cattle.", "Ten Octo-sexagintilli-septen-quadraginta-octingent-illion (10^206,545)", "Ranching", "pasture"),
    AchievementDef(V(1834097, 1), "1G", "How Many Books Can Exist?", "The Library of Babel Does End!", "The Library of Babel is a thought experiment asking if a library could contain every possible book such that each book is 410 pages lone, with 40 lines per page, 80 characters per line, and  each of those characters being one of 25 possible characters in total.", "Hundred Un-deci-ses-centilli-quattuor-sexaginta-tre-cent-illion (10^1,834,097)", "Finite Literature", "library"),
    AchievementDef(V(8924728, 1), "1G", "The Bard's Monkey Problem", "This is a classic example about the nature of infinity.", "The probability that a monkey randomly typing at a typewriter produces the complete works of William Shakespeare is 1 out of 48^5.3 million or so - equal to about 7.66*10^8924727", "Ten Billi-quattuor-septuaginta-nongentilli-octo-nongent-illion (10^8,924,728)", "Monkey Business", "monkey"),
    AchievementDef(V(41024320, 1), "1H", "How far have we looked for indivisbility?", "The Largest Prime Ever", "The largest prime number ever found was just found in 2024! It is exactly (2^136279841) - 1.", "Ten Tre-decilli-quattuor-septuaginta-sescentilli-duo-septuaginta-septingent-illion (10^41,024,320)", "PRIME!!!", "prime"),
    AchievementDef(V(1333333365, 1), "1J", "How long can a number name be?", "The Longest -illion 1", "-illion prefixes are a fast way to get a long name for a number if you know what you're doing!", "One Quattuor-quadraginta-quadrin-gentilli-quattuor-quadraginta-quadrin-gentilli-quattuor-quin-quaginta-quadrin-gent-illion (10^1,333,333,365)", "Long Number 1", "long1"),
    AchievementDef(V(15, 1, 1), "2A", "How far can you go in the game that always has its next update 5 hours away?", "Limit of Hevipelle's Game", "10^10^15 is the upper limit of how much antimatter you can have in Hevipelle's hit game Antimatter Dimensions.", "One Maximusquadrillion (10^10^15)", "Blurple Checkerboard", "antimatter"),
    AchievementDef(V(37, 1, 1), "2A", "Ancient Googology?? Starring the Buddha??", "The Buddha's Largest Number", "In Chapter 30 of the Avatamsaka Sutra, the Buddha teaches a king about large numbers. The maximum number listed is 10^(5*2^124), which is roughly 10^(1.33*10^37). ", "Hundred Quin-trigintilli-ses-quadraginta-quadringentilli-noven-septuagintilli-septem-octoginta-octingentilli-septe-nonaginta-quingentilli-ses-quin-quaginta-septingentilli-deci-ses-centilli-octo-sexaginta-septingentilli-octo-octoginta-centilli-quattuor-septuaginta-ducentilli-duo-quadraginta-centilli-duo-viginti-quingentilli-quin-vigin-tillion (10^10^37)", "Buddhism", "buddha"),
    AchievementDef(V(102, 1, 1), "2B", "What is One Second of Eternity?", "SCP-7179: E is for Eternity", "In SCP-7179, a googol factorial years (roughly a little larger than a googolplex) was described as being one second of eternity.", "One Fzgoogol (10^10^102)", "Secure. Contain. Protect.", "SCP"),
    AchievementDef(V(1997, 1, 1), "2B", "So much of a Goliath...", "The Devil in the Binary", "A Goliath number is a power of two such that the dgits include 666 instances of '666'.", "One Logolplex (10^10^1997)", "DemonBeeg", "bigDemon"),
    AchievementDef(V(3981, 1, 1), "2B", "Creeper? Aw man...", "So we back in the mines...", "10^10^215 is defined as the Minecraftplex - it is approximately the total number of possible ways blocks can be placed in a Minecraft world.", " One Googol-un-septuaginti-gong (10^10^3981)", "BEHIND YOU!", "creeper"),
    AchievementDef(V(4778815304, 1, 1), "2C", "TEMU version of Steam", "AI Slop Game Replica Central", "10^10^4,778,815,304 is definied as the Robloxplex - it is the estimated total number of games possible in the controversial game platform named Roblox.", "One Googol-plexi-chilia-tetra-gegi-gong (10^10^4,778,815,304)", "Tallarico's Victim", "oof"),
    AchievementDef(V(34, 1, 1, 1), "2C", "Numberphile talked about this in 2015.", "Skewes the Nerd", "In 1933, using the Riemann Hypothesis, someone named Stanley Skewes found the upper bound for when the prime counting function would exceed the logarithmic integral - at 10^10^10^34.", "Ten to the Ten to the Ten to Thirty-Four (10^10^10^34)", "Riemann Party", "skewes"),
    AchievementDef(V(122, 1, 1, 1, 1, 1), "2G", "What is Reality's Wavelength?", "Poincare's Recurrence for the entire Universe", "A mathematician named Jon Page recently estimated the universe was at least 10^10^10^122 megaparsecs across. 10^10^10^10^10^122 would be the Poincare recurrence time of all the matter in a universe that size.", "Ten to the Ten to the Ten to the Ten to the Ten to One Hundred and Twenty Two (10^10^10^10^10^122)", "The Eternal Loop", "cycles"),
    AchievementDef(V(9999999999, 9, 9, 9, 9, 9, 9, 9, 9, 8, 8, 8, 8, 8, 8, 8, 8, 7, 7, 7, 7, 7, 7, 7, 7, 6, 6, 6, 6, 6, 6, 6, 6, 5, 5, 5, 5, 5, 5, 5, 5, 4, 4, 4, 4, 4, 4, 4, 4, 3, 3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1), "3K", "MAXIMUM SPEARS! FUHUHU!!!", "The Deepest Corner", "This is the longest number that can occur in the number space for a long while. Savor it.", "'Undyne-kaxis'? (Name I made up) (10^^^^^^^^^10^^^^^^^^^10^^^^^^^^^10^^^^^^^^^10^^^^^^^^^10^^^^^^^^^10^^^^^^^^^10^^^^^^^^^10^^^^^^^^10^^^^^^^^10^^^^^^^^10^^^^^^^^10^^^^^^^^10^^^^^^^^10^^^^^^^^10^^^^^^^^10^^^^^^^10^^^^^^^10^^^^^^^10^^^^^^^10^^^^^^^10^^^^^^^10^^^^^^^10^^^^^^^10^^^^^^10^^^^^^10^^^^^^10^^^^^^10^^^^^^10^^^^^^10^^^^^^10^^^^^^10^^^^^10^^^^^10^^^^^10^^^^^10^^^^^10^^^^^10^^^^^10^^^^^10^^^^10^^^^10^^^^10^^^^10^^^^10^^^^10^^^^10^^^^10^^^10^^^10^^^10^^^10^^^10^^^10^^^10^^^10^^10^^10^^10^^10^^10^^10^^10^^10^10^10^10^10^10^10^10^9,999,999,999)", "NGAAAHHH!!", "undying"),
    #AchievementDef(V(), "", "", "", "", "", "", ""),
    ]
THEME_COLORS = {
    k: Theme(*v) for k, v in {
        "default": ("#d9d9d9", "black", "#f0f0f0", "Arial"),
        "69": ("#ffc0cb", "black", "#ffe4e1", "Comic Sans MS"),
        "666": ("#8b0000", "white", "#4a0000", "Impact"),
        "hackorz": ("#002b00", "#00ff00", "#001100", "Consolas"),
        "spaceballs": ("#2f4f4f", "white", "#1a2f2f", "Courier New"),
        "money": ("#006400", "gold", "#003300", "Georgia"),
        "AttUQoLtUaE": ("#4b0082", "white", "#2e0854", "Trebuchet MS"),
        "cosmos": ("#0b0b23", "#00ffff", "#050511", "Verdana"),
        "light": ("#ffffff", "#00008b", "#e0e0e0", "Arial"),
        "diversity": ("#ff8c00", "black", "#cc7000", "Tahoma"),
        "particles": ("#4682b4", "white", "#2d5986", "Arial"),
        "binary": ("#003300", "#33ff33", "#001a00", "Consolas"),
        "dmca": ("#cc0000", "white", "#800000", "Impact"),
        "pasture": ("#556b2f", "#ffffe0", "#38471f", "Georgia"),
        "library": ("#d2b48c", "#3e2723", "#b59a72", "Times New Roman"),
        "monkey": ("#8b4513", "#ffebcd", "#5c2c16", "Comic Sans MS"),
        "prime": ("#483d8b", "#e6e6fa", "#30285a", "Trebuchet MS"),
        "long1": ("#708090", "#ffffff", "#4f5d6a", "Verdana"),
        "antimatter": ("#87ceeb", "#000080", "#56b4d3", "Arial"),
        "buddha": ("#ffd700", "#8b0000", "#cca100", "Georgia"),
        "SCP": ("#363636", "#dcdcdc", "#222222", "Courier New"),
        "bigDemon": ("#191970", "#00ffff", "#0f0f47", "Impact"),
        "creeper": ("#006400", "#adff2f", "#003300", "Consolas"),
        "oof": ("#0000cd", "#ffffff", "#00008b", "Tahoma"),
        "skewes": ("#555555", "#ffffff", "#333333", "Arial"),
        "cycles": ("#2f4f4f", "#adff2f", "#1c3030", "Verdana"),
        "center": ("#7399d8", "#015bae", "#536fa9", "Arial"),
    }.items()}

# =====================================================================
# 2. GAME STATE & RULES
# =====================================================================

class GameState:
    def __init__(self):
        self.current_save, self.autosave_job, self.loading = -1, None, False
        self.reset()
    def reset(self):
        self.arrows, self.n, self.places = [], 0, []  # places: the digit buttons on show (0 = ones ... 9 = billions)
        self.ach = self.bronze = self.silver = self.points = self.to_collect = 0
        self.stage = 0  # The stage (medal row) being played; checkpoints can set it below state.silver
    @property
    def value(self): return V(self.n, *self.arrows)
    @value.setter
    def value(self, v): self.arrows, self.n = list(v[0]), v[1]

state = GameState()
savestates = []
view = SimpleNamespace(background="default", auto={"click": True, "recurse": False}, interval=AUTO_INTERVAL_MS, tick_job=None, phase=0)

def trailing_run(): return next((i for i, x in enumerate(reversed(state.arrows)) if x != state.arrows[-1]), len(state.arrows)) if state.arrows else 0
def recurse_action():
    if state.stage == 2 and state.n >= 10 ** 10: return "append"  # Power towers: add a level
    if state.stage == 3 and state.arrows and state.value < V(10, 10):  # Up-arrows
        merge_threshold = 2 if state.arrows[-1] + 1 > max(state.arrows) else 1
        if state.n == 10 and trailing_run() >= merge_threshold: return "merge"
        if state.n >= 10 ** 10 or (state.n >= 100 and str(state.n).rstrip("0") == "1"): return "append"
    return None
def digits_frozen(): return state.value >= V(10, 10) or state.n >= 10 ** 10 or (recurse_action() == "merge" and trailing_run() >= 9)  # Nine matching arrows must be merged
def digit_text(place): return "10" if place == 9 and state.n >= 10 ** 10 else str(state.n // 10 ** place % 10)
def auto_unlocked(): return state.current_save >= 0 and bronzes[0].enabled  # Medal 0A unlocks when the number first reaches 10
def auto_recurse_unlocked(): return state.current_save >= 0 and state.silver >= 3  # Silver Medal 2Z unlocks the up-arrows stage
def pct(done, total): return f"{done}/{total} ({100 * done / total:.2f}%)"
def refresh_stats(): ui.refresh_stats([f"Achievements Collected: {pct(state.ach, len(ACHIEVEMENTS))}", f"Bronze Medals Collected: {pct(state.bronze, len(BRONZE_MEDALS))}", f"Silver Medals Collected: {pct(state.silver, len(SILVER_MEDALS))}", f"Medal Points: {state.points}", "Medals" if state.to_collect == 0 else f"Medals ({state.to_collect})"])
def write_saves(): ui.write_saves_text("".join(line + "\n" for line in savestates))
def refresh_save_list(): ui.refresh_save_list([[index, save_preview(line), index != state.current_save] for index, line in enumerate(savestates) if ";" in line])

class Collectible:
    ICONS = {"ach": "🏅", "bronze": "🥉", "silver": "🥈"}
    def __init__(self, kind, key, hint, text, at):
        self.kind, self.key, self.hint, self.text, self.at = kind, key, hint, text, at
        self.clickable = kind != "ach"
        self.is_collected = self.enabled = False
        self.index, self.icon, self.hover_text, self.milestone_text = 0, "", hint, None
    def set_icon(self, icon):  # Also redraws a silver medal's milestone button and an achievement's theme button
        self.icon = icon
        ui.draw_collectible(self.kind, self.index, self.icon, self.hover_text, self.enabled, self.is_collected)
    def reset(self):
        self.is_collected, self.enabled, self.hover_text = False, not self.clickable, self.hint
        self.set_icon("❓" if self.enabled else "🔒")
    def set_enabled(self, status=True):
        if self.clickable and status and not self.enabled:
            state.to_collect += 1
            refresh_stats()
        self.enabled = status
        self.set_icon(self.icon if self.is_collected else "❓" if status else "❌")
    def collect(self):
        if not self.enabled or self.is_collected: return False
        self.is_collected, self.hover_text = True, self.text
        if self.kind == "ach": state.ach += 1
        else:
            state.to_collect -= 1
            if self.kind == "bronze": state.bronze, state.points = state.bronze + 1, state.points + 1
            else:
                state.silver, state.stage, state.points, state.value = state.silver + 1, state.silver + 1, 0, self.at
                state.places = []
        self.set_icon(self.ICONS[self.kind])
        refresh_stats()
        return True

bronzes = [Collectible("bronze", m.medal_id, f"Medal {m.medal_id}\nDesc: ???", f"{m.title}\nDesc: {m.desc}", m.at) for m in BRONZE_MEDALS]
silvers = [Collectible("silver", m.medal_id, f"Medal {m.medal_id}\nDesc: Costs 10 Medal Points.", f"{m.title}\nDesc: {m.desc}", m.at) for m in SILVER_MEDALS]
for row, (silver, m) in enumerate(zip(silvers, SILVER_MEDALS)): silver.milestone_text = m.text or f"MILESTONE {row} ACHIEVED"
MEDAL_ROWS = [(bronzes[row * 10:(row + 1) * 10], silvers[row] if row < len(silvers) else None) for row in range((len(bronzes) + 9) // 10)]
medals = [c for row_bronzes, silver in MEDAL_ROWS for c in row_bronzes + ([silver] if silver else [])]  # In collection order
achievements = [Collectible("ach", number, f"Name: ???\nCollect before Medal {a.before_medal}.\nHint: {a.hint}", f"{a.title}\nDesc: {a.desc}", a.target) for number, a in enumerate(ACHIEVEMENTS, start=1)]

for group in (medals, achievements): 
    for index, c in enumerate(group): c.index = index  # How the interface tells medals (and achievements) apart
    
MEDAL_KEYS = [c.key for c in medals]

# =====================================================================
# 3. GAME FLOW, SAVING & LOADING
# =====================================================================

def update_bg(name):
    view.background = name
    ui.apply_theme(name, *THEME_COLORS.get(name, THEME_COLORS["default"]))
def toggle_auto(kind):  # kind: "click" or "recurse"
    view.auto[kind] = not view.auto[kind]
    ui.show_auto(view.auto["click"], view.auto["recurse"])
def set_interval(ms):
    view.interval = int(float(ms))
    schedule_tick()
def click_medal(index):
    if medals[index].collect(): update_main()
    check_silver_unlock()
def check_silver_unlock():
    widget = next((w for w in silvers if not w.is_collected), None)
    if widget and not widget.enabled and state.points >= 10:
        widget.set_enabled()
        if not state.loading: ui.msg_box("MILESTONE ACHIEVED", widget.milestone_text)
def add_to_value(amount):
    state.n += amount
    update_main()
def press_digit(place): add_to_value(10 ** place)
def checkpoint(row):  # Medal row buttons: rewind to the start of that row's stage, keeping medals and achievements
    if row and not silvers[row - 1].is_collected: return
    state.stage, state.value, state.places = row, SILVER_MEDALS[row - 1].at if row else V(0), []
    for widget in achievements:  # Achievements ahead of the checkpoint can be collected again
        if not widget.is_collected and widget.at > state.value: widget.set_enabled()
    update_main()
    ui.show_screen("game")
def recurse():
    action = recurse_action()
    if action == "merge":  # 10^^10^^10 -> 10^^^3, 10^^10 -> 10^^^2: k matching arrows followed by 10 become one more arrow, then k + 1
        run = trailing_run()
        state.value = V(run + 1, *state.arrows[:-run], state.arrows[-1] + 1)
    elif action == "append": state.value = V(len(str(state.n)) - 1, *state.arrows, 1)
    state.places = []
    update_main()
def update_main():
    state.n = min(state.n, 10 ** 10)
    if state.value < V(10, 10): state.places += [p for p in range(10) if p not in state.places and (p == 0 or state.n >= 10 ** p)]
    for widget in bronzes:
        if not widget.enabled and state.value >= widget.at: widget.set_enabled()
    for widget in achievements:
        if widget.enabled and not widget.is_collected:
            if state.value == widget.at: widget.collect()
            elif state.value > widget.at: widget.set_enabled(False)  # Passed it: missed for good
    named = [(at, name) for at, name in EXTRA_NAMES if state.value >= at] + [(m.at, m.name) for m in BRONZE_MEDALS if state.value >= m.at]
    named += [(a.target, a.number_name) for w, a in zip(achievements, ACHIEVEMENTS) if w.is_collected and state.value >= a.target]
    ui.draw_game("Last Significant Number: " + (max(named, key=lambda x: x[0])[1] if named else "Zero"), "".join(f"10{'^' * a}" for a in state.arrows) + str(state.n), [f"10{'^' * a}" for a in state.arrows], [[p, digit_text(p)] for p in sorted(state.places, reverse=True)], digits_frozen(), bool(recurse_action()), auto_unlocked(), auto_recurse_unlocked())
def schedule_tick():
    if view.tick_job is not None: ui.cancel(view.tick_job)
    view.tick_job = ui.after(view.interval // 2, auto_tick)
def auto_tick():  # Runs every half interval, alternating, so each automation fires once per interval, offset by half from the other
    view.tick_job, view.phase = None, view.phase ^ 1
    schedule_tick()
    if ui.modal_open(): return
    if view.phase: auto_click()
    elif view.auto["recurse"] and auto_recurse_unlocked() and recurse_action(): recurse()
def auto_click():  # Unlocked once the tens place is reached: presses the second-largest digit button
    if not view.auto["click"] or not auto_unlocked() or len(state.places) < 2 or digits_frozen(): return
    place = sorted(state.places)[-2]
    ui.flash_digit(place)
    add_to_value(10 ** place)
def parse_save(line):
    medal_part, _, ach_part = line.partition(";")
    medal = medal_part.strip()
    tokens = (t.strip().lower() for t in ach_part.split(","))
    return (medal if medal in MEDAL_KEYS else None), [int(t[3:]) for t in tokens if t.startswith("ach") and t[3:].isdigit()]
def save_preview(line):
    medal, achs = parse_save(line)
    if medal is None and not achs: return "Empty Save\n0 Achievements"
    return f"Latest medal: Medal {medal or 'None'}\n{len(achs)} Achievement(s)"
def save_current(*_):
    if 0 <= state.current_save < len(savestates):
        latest = None
        for medal in medals:
            if not medal.is_collected: break
            latest = medal.key
        achs = ", ".join(f"ach{a.key}" for a in achievements if a.is_collected)
        savestates[state.current_save] = f"{latest or 'None'}; {achs or 'None'}"
        write_saves()
def schedule_autosave():
    if state.autosave_job is not None: ui.cancel(state.autosave_job)
    state.autosave_job = ui.after(30000, autosave)
def autosave():
    state.autosave_job = None
    save_current()
    refresh_save_list()
    schedule_autosave()
def reset_session():
    state.reset()
    for widget in medals + achievements: widget.reset()
    update_bg("default")
def load_save(index):
    state.loading, state.current_save = True, index
    reset_session()
    last_medal, ach_numbers = parse_save(savestates[index])
    if last_medal:
        last_index = MEDAL_KEYS.index(last_medal)
        for medal in medals[:last_index + 1]:
            medal.set_enabled()
            medal.collect()
        state.value = medals[last_index].at  # Resume at the last medal's number
    check_silver_unlock()
    for number in ach_numbers:
        if 1 <= number <= len(achievements): achievements[number - 1].collect()
    state.loading = False
    refresh_stats()
    update_main()  # Also marks every achievement already passed as missed
    ui.set_locked(False)
    refresh_save_list()
    schedule_autosave()
    ui.show_screen("game")
def create_save():
    max_saves = ui.save_capacity("".join(line + "\n" for line in [f"{MEDAL_KEYS[-1]}; " + ", ".join(f"ach{c.key}" for c in achievements)]))
    if len(savestates) >= max_saves:
        ui.msg_box("SAVE LIMIT REACHED", f"You can keep up to {max_saves} save files. Delete one to make room for a new one.")
        return
    savestates.append("None; None")
    write_saves()
    load_save(len(savestates) - 1)
    ui.msg_box("INTRODUCTION TO NUMBERS", INTRO_TEXT)
def delete_save(index):
    if not 0 <= index < len(savestates): return
    savestates.pop(index)
    write_saves()
    if state.current_save > index: state.current_save -= 1
    refresh_save_list()
def end_session():  # Web "Quit Game": a web page can't close its own tab, so save, then go back to the start-up state
    if state.current_save < 0: return
    save_current()
    if state.autosave_job is not None: ui.cancel(state.autosave_job)
    state.autosave_job, state.current_save = None, -1
    reset_session()
    refresh_stats()
    update_main()
    ui.set_locked(True)
    refresh_save_list()
    ui.show_screen("settings")
    ui.msg_box("GAME CLOSED", "Your progress has been saved. You can close this tab, or load a save to keep playing.")

# =====================================================================
# 4. DESKTOP INTERFACE (tkinter)
# =====================================================================

class DesktopUI:
    def __init__(self):
        self.root = root = tk.Tk()
        root.title("Road Towards Infinity")
        root.resizable(False, False)
        root.iconphoto(False, tk.PhotoImage(file=str(ASSET_DIR / "icon.png")))
        root.protocol("WM_DELETE_WINDOW", self.quit)  # Closing the window saves first, like Quit Game
        self.wrap_font = tkfont.Font(root, family="Arial", size=-12, weight="bold")
        self.shader = Image.open(ASSET_DIR / "backgrounds/shader.png").convert("L").point(lambda v: int(255 - 0.35 * (255 - min(255, v * 255 / 150))))
        self.top_height = self.value_width = 0
        self.window_width, self.screen, self.modals, self.layout_pending, self.fit_cache = 1280, None, 0, set(), {}
        self.background, self.theme, self.shader_on, self.auto_on, self.recurse_on, self.show_recurse = "default", THEME_COLORS["default"], True, True, False, False
        self.canvases = game, settings, ach, medal = tuple(self.make_scroll_canvas() for _ in range(4))
        self.screens = dict(zip(("game", "settings", "ach", "medals"), self.canvases))
        self.scrollbar_w = game.scrollbar.winfo_reqwidth()
        menus = tk.Frame(root)
        menus.pack(side="bottom", fill="x")
        stats = tk.Frame(game.container)  # The number display sits above the game's scrolling area, so it never scrolls away
        stats.pack(side="top", fill="x", before=game.scrollbar)  # Packed first so it spans the full width, scrollbar included
        self.num_name, self.num_number = (tk.Label(stats, justify="center", anchor="center") for _ in range(2))
        self.num_name.raw = self.num_number.raw = ""
        self.image_label = tk.Label(stats, borderwidth=2, relief="raised")
        self.auto_button = tk.Button(game, text="Auto-Click: On", font=("Arial", 12, "bold"), command=lambda: toggle_auto("click"))
        self.auto_window = game.create_window(20, 20, window=self.auto_button, anchor="nw", tags="content", state="hidden")
        self.recurse_auto_button = tk.Button(game, text="Auto-Recurse: Off", font=("Arial", 12, "bold"), command=lambda: toggle_auto("recurse"))
        self.recurse_auto_window = game.create_window(0, 20, window=self.recurse_auto_button, anchor="nw", tags="content", state="hidden")  # Placed beside Auto-Click by refresh_highlights
        self.buttons_frame = tk.Frame(game)
        self.buttons_frame.pack_propagate(False)
        self.buttons_window = game.create_window(20, 30 + self.auto_button.winfo_reqheight(), window=self.buttons_frame, anchor="nw", tags="content")
        self.recurse_button = tk.Button(self.buttons_frame, text="Recurse!", command=recurse, font=("Arial", 20, "bold"), highlightthickness=0, bd=5, highlightbackground="gray", relief="raised")
        self.digit_buttons, self.exponent_labels = {}, []
        self.ach_stats = self.stat_label(ach)
        self.ach_stats_window = ach.create_window(0, 0, window=self.ach_stats, anchor="nw", tags="content")
        self.medal_stats = tk.Frame(medal)
        self.medal_stats_window = medal.create_window(0, 0, window=self.medal_stats, anchor="nw", tags="content")
        medal_stat_labels = [self.stat_label(self.medal_stats) for _ in range(3)]
        for label in medal_stat_labels: label.pack(side="left", fill="both", expand=True)
        self.medal_grid = tk.Frame(medal, padx=10, pady=10)
        self.medal_grid_window = medal.create_window(0, 0, window=self.medal_grid, anchor="nw", tags="content")
        self.shader_toggle_frame = tk.Frame(settings)
        tk.Label(self.shader_toggle_frame, text="Background Shader").pack(side="top", fill="x", expand=True, pady=(10, 0))
        self.shader_button = tk.Button(self.shader_toggle_frame, command=self.toggle_shader)
        self.shader_button.pack(side="top", fill="x", expand=True)
        self.interval_scale = tk.Scale(self.shader_toggle_frame, label="Automation Interval (ms)", orient="horizontal", length=200, command=set_interval)
        self.interval_scale.pack(side="top", fill="x", expand=True, pady=(10, 0))
        self.bgs_frame = tk.Frame(settings)
        tk.Label(self.bgs_frame, text="Unlocked Backgrounds").pack(side="top", fill="x", expand=True)
        self.theme_buttons = {"default": tk.Button(self.bgs_frame, text="Default", command=lambda: update_bg("default"))}
        self.theme_buttons["default"].pack(side="top", fill="x", expand=True)
        self.bgs_grid = tk.Frame(self.bgs_frame)
        self.bgs_grid.pack(side="top", fill="both", expand=True)
        self.saves_frame = tk.Frame(settings)
        tk.Label(self.saves_frame, text="Manage save states here!").pack(side="top", fill="x", expand=True)
        tk.Button(self.saves_frame, text="Create New Save File", command=create_save).pack(side="top", fill="x", expand=True)
        self.save_rows = []
        settings.create_window(0, 0, window=self.shader_toggle_frame, anchor="nw", tags="content")
        self.bgs_window = settings.create_window(0, 0, window=self.bgs_frame, anchor="ne", tags="content")
        self.saves_window = settings.create_window(0, 0, window=self.saves_frame, anchor="n", tags="content")
        game.layout_fn, settings.layout_fn, ach.layout_fn, medal.layout_fn = (lambda: None), self.layout_settings, self.layout_achievements, self.layout_medals
        for widget, canvas in ((self.buttons_frame, game), (self.shader_toggle_frame, settings), (self.bgs_frame, settings), (self.saves_frame, settings), (self.medal_stats, medal), (self.medal_grid, medal)): self.watch_size(widget, canvas)
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"): root.bind_all(sequence, self.on_mousewheel)
        def menu_button(text, command, **options):
            button = tk.Button(menus, text=text, command=command, **options)
            button.pack(side="left", fill="both", expand=True)
            return button
        menu_button("Settings", lambda: self.show_screen("settings"))
        game_btn = menu_button("Game", lambda: self.show_screen("game"))
        menu_button("Quit Game", self.quit, fg="red")
        achs_btn = menu_button("Achievements", lambda: self.show_screen("ach"))
        medals_btn = menu_button("Medals", lambda: self.show_screen("medals"))
        self.locked_buttons = (game_btn, achs_btn, medals_btn)
        self.stat_labels = [self.ach_stats, *medal_stat_labels, medals_btn]
        self.set_locked(True)
        self.set_size()
    def build(self, rows, ach_count, themes, interval):  # rows: [bronze indices, silver index or None, milestone text]; themes: [label, file]; interval: [min, max, step, start]
        self.interval_scale.config(from_=interval[0], to=interval[1], resolution=interval[2])
        self.interval_scale.set(interval[3])
        self.medal_cells, self.milestone_buttons, self.row_buttons, prev_silver = {}, {}, {}, None
        for row, (bronze_indices, silver, milestone_text) in enumerate(rows):
            row_button = tk.Button(self.medal_grid, text=f"Row {row}:", font=("Arial", 24), command=lambda r=row: checkpoint(r))
            row_button.grid(row=row, column=0, padx=5, pady=5, sticky="w")
            if prev_silver is not None: self.row_buttons[prev_silver] = row_button  # Unlocked by the previous row's silver medal
            prev_silver = silver
            indices = bronze_indices + ([silver] if silver is not None else [])
            for col, index in enumerate(indices, start=1):
                self.medal_cells[index] = self.cell(self.medal_grid, lambda i=index: click_medal(i))
                self.medal_cells[index].grid(row=row, column=col, padx=5, pady=5)
            if silver is not None:
                self.milestone_buttons[silver] = tk.Button(self.medal_grid, text="See Row Completion\nMilestone Text", state=tk.DISABLED, command=lambda t=milestone_text: self.msg_box("MILESTONE ACHIEVED", t))
                self.milestone_buttons[silver].grid(row=row, column=len(indices) + 1, padx=5, pady=5)
        self.ach_cells = [self.cell(self.screens["ach"]) for _ in range(ach_count)]
        self.bg_buttons = [tk.Button(self.bgs_grid, text=label, command=lambda f=file: update_bg(f)) for label, file in themes]
        self.theme_buttons.update({file: button for (_, file), button in zip(themes, self.bg_buttons)})
    def make_scroll_canvas(self):
        container = tk.Frame(self.root)
        canvas = tk.Canvas(container, highlightthickness=0, yscrollincrement=20)
        canvas.container = container
        canvas.scrollbar = tk.Scrollbar(container, orient="vertical", command=lambda *args: self.scroll(canvas, *args))
        canvas.config(yscrollcommand=lambda first, last: (canvas.scrollbar.set(first, last), canvas.coords("tile_bg", 0, canvas.canvasy(0))))
        canvas.scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        canvas.bind("<Configure>", lambda e: self.request_layout(canvas))
        return canvas
    def stat_label(self, parent): return tk.Label(parent, font=("Arial", 12, "bold"), borderwidth=2, relief="raised")
    def scroll(self, canvas, *args):
        canvas.yview(*args)
        canvas.coords("tile_bg", 0, canvas.canvasy(0))
    def request_layout(self, canvas):
        if canvas in self.layout_pending: return
        self.layout_pending.add(canvas)
        canvas.after_idle(self.run_layout, canvas)
    def run_layout(self, canvas):
        try:
            canvas.update_idletasks()
            if canvas.winfo_width() > 1:
                canvas.layout_fn()
                bbox = canvas.bbox("content")
                canvas.config(scrollregion=(0, 0, canvas.winfo_width(), max(canvas.winfo_height(), bbox[3] + 20 if bbox else 0)))
        finally: self.layout_pending.discard(canvas)
    def watch_size(self, widget, canvas):
        def on_configure(e):
            if getattr(widget, "_last_size", None) != (e.width, e.height):
                widget._last_size = (e.width, e.height)
                self.request_layout(canvas)
        widget.bind("<Configure>", on_configure, add="+")
    def on_mousewheel(self, event):
        try:
            if self.screen is None or event.widget.winfo_toplevel() is not self.root: return
        except (AttributeError, KeyError, tk.TclError): return
        if event.num in (4, 5): steps = -1 if event.num == 4 else 1  # Linux
        else: steps = -int(event.delta / 120) or (-1 if event.delta > 0 else 1)  # Windows / macOS
        self.scroll(self.screen, "scroll", steps * 3, "units")
    def layout_achievements(self, pad=15, gap=10):
        ach = self.screens["ach"]
        width = ach.winfo_width()
        ach.itemconfig(self.ach_stats_window, width=width)
        ach.update_idletasks()
        x, y, row_h = pad, pad + self.ach_stats.winfo_reqheight(), 0
        ach.delete("floating")
        for cell in self.ach_cells:
            w_w, w_h = cell.winfo_reqwidth(), cell.winfo_reqheight()
            if x + w_w > width - pad: x, y, row_h = pad, y + row_h + gap, 0
            ach.create_window(x, y, window=cell, anchor="nw", tags=("floating", "content"))
            x, row_h = x + w_w + gap, max(row_h, w_h)
    def layout_medals(self):
        medal = self.screens["medals"]
        medal.itemconfig(self.medal_stats_window, width=medal.winfo_width())
        medal.coords(self.medal_grid_window, 0, self.medal_stats.winfo_reqheight())
    def layout_settings(self):
        settings, width = self.screens["settings"], self.screens["settings"].winfo_width()
        settings.coords(self.bgs_window, width, 0)
        settings.coords(self.saves_window, (self.shader_toggle_frame.winfo_reqwidth() + width - self.bgs_frame.winfo_reqwidth()) / 2, 0)
    def layout_game_widgets(self, margin=20, pad=10, gap=10):
        widgets = list(self.exponent_labels) + [self.digit_buttons[p] for p in sorted(self.digit_buttons, reverse=True)]
        if self.show_recurse: widgets.append(self.recurse_button)
        else: self.recurse_button.place_forget()
        game = self.screens["game"]
        if not widgets: return game.itemconfig(self.buttons_window, state="hidden")
        self.buttons_frame.update_idletasks()
        max_row_w = self.window_width - 2 * margin - 2 * pad  # Wrap before running off the window
        labels = set(self.exponent_labels)
        x = y = row_h = content_w = 0
        prev = None
        for w in widgets:
            w_w, w_h = w.winfo_reqwidth(), w.winfo_reqheight()
            spacing = 0 if prev in labels and w in labels else gap  # Exponent labels sit flush: 10^^10^^10^^
            if x > 0 and x + spacing + w_w > max_row_w: x, y, row_h = 0, y + row_h + gap, 0
            elif x > 0: x += spacing
            w.place(x=pad + x, y=pad + y)
            content_w = max(content_w, x + w_w)
            x, row_h, prev = x + w_w, max(row_h, w_h), w
        frame_w, frame_h = content_w + 2 * pad, y + row_h + 2 * pad
        self.buttons_frame.config(width=frame_w, height=frame_h)
        game.itemconfig(self.buttons_window, width=frame_w, height=frame_h, state="normal")
    def set_size(self):
        self.root.geometry(f"{1280}x{720}")
        self.window_width = 1280 - self.scrollbar_w  # Width of the game's scrolling area (the scrollbar takes a strip off the right)
        spacer_image = Image.open(ASSET_DIR / "spacer.png")
        spacer_image.thumbnail((216, 144), Image.Resampling.LANCZOS)
        self.image_label.image = ImageTk.PhotoImage(spacer_image)
        self.image_label.config(image=self.image_label.image)
        self.image_label.pack_forget()
        self.image_label.pack(expand=True, fill="y")
        self.value_width, self.top_height = 530, 148  # Size of each number label; set_label shrinks the text to fit
        self.num_name.place(x=0, y=0, width=530, height=148)
        self.num_number.place(x=750, y=0, width=530, height=148)
        self.refit()
        for canvas in self.canvases: self.tile_background(canvas)
        self.layout_game_widgets()
    def wrap_lines(self, text, wrap_w):
        out = []
        for para in text.split("\n"):
            current = ""
            words = para.split()
            for w_idx, word in enumerate(words):
                for token in re.findall(r'10|\^+|[a-zA-Z0-9]+|[^\w\s]', word) or list(word):
                    for piece in list(token) if self.wrap_font.measure(token) > wrap_w else [token]:
                        trial = current + piece if current else piece
                        if current and self.wrap_font.measure(trial) > wrap_w:
                            out.append(current)
                            current = piece
                        else: current = trial
                if w_idx < len(words) - 1:
                    if self.wrap_font.measure(current + " ") > wrap_w:
                        out.append(current)
                        current = ""
                    else: current += " "
            out.append(current)
        return out
    def fits(self, text, wrap_w, max_h, size):
        self.wrap_font.configure(family=self.theme.font, size=-size)
        lines = self.wrap_lines(text, wrap_w)
        return self.wrap_font.metrics("linespace") * len(lines) <= max_h and all(self.wrap_font.measure(l) <= wrap_w for l in lines)
    def set_label(self, label, raw):
        label.raw, font = raw, self.theme.font
        wrap_w, max_h = int(self.value_width - 15), int(self.top_height)
        if wrap_w <= 0 or max_h <= 0: return
        key = (re.sub(r"\d", "0", raw), wrap_w, max_h, font)
        if key not in self.fit_cache:
            lo, hi = 4, max(12, int(max_h * 0.5))
            if self.fits(raw, wrap_w, max_h - 6, lo):
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    lo, hi = (mid, hi) if self.fits(raw, wrap_w, max_h - 6, mid) else (lo, mid - 1)
            self.fit_cache[key] = lo
        self.wrap_font.configure(family=font, size=-self.fit_cache[key])
        label.config(text="\n".join(self.wrap_lines(raw, wrap_w)), wraplength=wrap_w, font=(font, -self.fit_cache[key], "bold"))
    def refit(self):
        for label in (self.num_name, self.num_number): self.set_label(label, label.raw)
    def cell(self, parent, on_click=None):
        cell = tk.Canvas(parent, width=50, height=50, highlightthickness=0, bd=5, highlightbackground="gray", relief="raised")
        cell.text_id, cell.hover, cell.tip = cell.create_text(30, 30, text="", font=("tahoma", "24", "normal")), "", None
        if on_click: cell.bind("<Button-1>", lambda e: on_click())
        cell.bind("<Enter>", lambda e: self.show_tip(cell))
        cell.bind("<Leave>", lambda e: self.hide_tip(cell))
        return cell
    def draw_collectible(self, kind, index, icon, hover, enabled, collected):
        cell = (self.ach_cells if kind == "ach" else self.medal_cells)[index]
        cell.itemconfig(cell.text_id, text=icon)
        cell.hover = hover
        if cell.tip: cell.tip.label.config(text=hover)
        if kind == "silver":
            self.milestone_buttons[index].config(state=tk.NORMAL if enabled else tk.DISABLED)
            if index in self.row_buttons: self.row_buttons[index].config(state=tk.NORMAL if collected else tk.DISABLED)
        if kind == "ach":
            button = self.bg_buttons[index]
            if not collected: button.grid_forget()
            elif not button.winfo_manager(): button.grid(row=index // 2, column=index % 2, sticky="nsew", padx=2, pady=2)
    def show_tip(self, cell):
        if cell.tip or not cell.hover: return
        cell.tip = tk.Toplevel(cell)
        cell.tip.wm_overrideredirect(True)
        cell.tip.wm_geometry(f"+{cell.winfo_rootx() + 20}+{cell.winfo_rooty() + cell.winfo_height() + 5}")
        cell.tip.label = tk.Label(cell.tip, text=cell.hover, justify=tk.LEFT, relief=tk.SOLID, borderwidth=1, font=("tahoma", "8", "normal"))
        cell.tip.label.pack(ipadx=1)
    def hide_tip(self, cell):
        if cell.tip:
            cell.tip.destroy()
            cell.tip = None
    def draw_game(self, name, number, exponents, digits, frozen, show_recurse, show_auto, show_auto_recurse):
        if [label.cget("text") for label in self.exponent_labels] != exponents:
            for label in self.exponent_labels: label.destroy()
            self.exponent_labels = [tk.Label(self.buttons_frame, text=t, font=(self.theme.font, 30, "bold"), bd=0, padx=0) for t in exponents]
        places = [place for place, _ in digits]
        for place in list(self.digit_buttons):
            if place not in places: self.digit_buttons.pop(place).destroy()
        for place, text in digits:
            if place not in self.digit_buttons: self.digit_buttons[place] = tk.Button(self.buttons_frame, command=lambda p=place: press_digit(p), font=(self.theme.font, 30, "bold"))
            self.digit_buttons[place].config(text=text, state=tk.DISABLED if frozen else tk.NORMAL)
        self.show_recurse = show_recurse
        self.layout_game_widgets()
        self.set_label(self.num_name, name)
        self.set_label(self.num_number, number)
        self.screens["game"].itemconfig(self.auto_window, state="normal" if show_auto else "hidden")
        self.screens["game"].itemconfig(self.recurse_auto_window, state="normal" if show_auto_recurse else "hidden")
    def flash_digit(self, place):  # Shows the auto-click pressing a button
        button = self.digit_buttons[place]
        button.config(relief="sunken")
        self.root.after(150, lambda: button.winfo_exists() and button.config(relief="raised"))
    def tiled(self, img, width, height):
        out = Image.new(img.mode, (width, height))
        for x in range(0, width, img.width):
            for y in range(0, height, img.height): out.paste(img, (x, y))
        return out
    def tile_background(self, canvas):
        canvas.update_idletasks()
        width, height = canvas.winfo_width(), canvas.winfo_height()
        key = (self.background, self.shader_on, width, height)
        if width <= 1 or height <= 1 or getattr(canvas, "_tile_key", None) == key: return
        bg_path = ASSET_DIR / f"backgrounds/{self.background}.png"
        if not bg_path.exists(): bg_path = ASSET_DIR / "backgrounds/default.png"
        img = self.tiled(Image.open(bg_path).convert("RGB"), width, height)
        if self.shader_on: img = ImageChops.multiply(img, Image.merge("RGB", (self.tiled(self.shader, width, height),) * 3))
        canvas.tiled_photo = ImageTk.PhotoImage(img)
        canvas.delete("tile_bg")
        canvas.create_image(0, canvas.canvasy(0), image=canvas.tiled_photo, anchor="nw", tags="tile_bg")
        canvas.tag_lower("tile_bg")
        canvas._tile_key = key
    def theme_widgets(self, widget, c):
        for child in widget.winfo_children():
            if hasattr(child, "text_id"):  # A medal or achievement
                child.config(bg=c.frame)
                child.itemconfig(child.text_id, fill=c.fg)
            elif isinstance(child, (tk.Button, tk.Label, tk.Scale)):
                parts = self.root.tk.splitlist(child.cget("font"))
                child.config(fg=c.fg, bg=c.frame, font=(c.font, parts[1] if len(parts) > 1 else 10, *parts[2:]))
                if isinstance(child, tk.Button): child.config(activebackground=c.fg, activeforeground=c.frame)
                if isinstance(child, tk.Scale): child.config(troughcolor=c.bg, activebackground=c.fg, highlightthickness=0)
            elif isinstance(child, tk.Frame): child.config(bg=c.frame)
            elif isinstance(child, tk.Scrollbar): child.config(bg=c.frame, troughcolor=c.bg, activebackground=c.fg)  # Some platforms (e.g. Windows) ignore these
            self.theme_widgets(child, c)
    def refresh_stats(self, texts):
        for label, text in zip(self.stat_labels, texts): label.config(text=text)
    def refresh_highlights(self):
        c = self.theme
        self.shader_button.config(text=f"Shader: {'On' if self.shader_on else 'Off'}")
        self.auto_button.config(text=f"Auto-Click: {'On' if self.auto_on else 'Off'}")
        self.recurse_auto_button.config(text=f"Auto-Recurse: {'On' if self.recurse_on else 'Off'}")
        self.screens["game"].coords(self.recurse_auto_window, 30 + self.auto_button.winfo_reqwidth(), 20)  # Just right of Auto-Click
        for button, active in [(b, name == self.background) for name, b in self.theme_buttons.items()] + [(self.shader_button, self.shader_on), (self.auto_button, self.auto_on), (self.recurse_auto_button, self.recurse_on)]: button.config(fg=c.frame if active else c.fg, bg=c.fg if active else c.frame, relief="sunken" if active else "raised")
    def toggle_shader(self):
        self.shader_on = not self.shader_on
        for canvas in self.canvases: self.tile_background(canvas)
        self.refresh_highlights()
    def show_auto(self, click_on, recurse_on):
        self.auto_on, self.recurse_on = click_on, recurse_on
        self.refresh_highlights()
    def apply_theme(self, name, bg, fg, frame, font):
        self.background, self.theme = name, Theme(bg, fg, frame, font)
        self.root.option_add("*Font", f"{{{font}}} 10")
        self.root.option_add("*Background", frame)
        self.root.option_add("*Foreground", fg)
        self.root.config(bg=bg)
        self.theme_widgets(self.root, self.theme)
        self.refresh_highlights()
        for canvas in self.canvases: self.tile_background(canvas)
        self.refit()
    def show_screen(self, name):
        self.screen = self.screens[name]
        for other in self.canvases:
            if other is not self.screen: other.container.pack_forget()
        self.screen.container.pack(fill=tk.BOTH, expand=True)
        self.tile_background(self.screen)
    def set_locked(self, locked):
        for button in self.locked_buttons: button.config(state=tk.DISABLED if locked else tk.NORMAL)
    def msg_box(self, title, text):
        self.modals += 1
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        tk.Label(dialog, text=text, padx=20, pady=20, justify="left", wraplength=0.5 * self.root.winfo_width()).pack(fill="both", expand=True)
        tk.Button(dialog, text="OK", command=dialog.destroy, width=10).pack(pady=10)
        dialog.transient(self.root)
        dialog.update()
        dialog.grab_set()
        dialog.wait_window()
        self.modals -= 1
    def modal_open(self): return self.modals > 0
    def after(self, ms, fn): return self.root.after(ms, fn)
    def cancel(self, job): self.root.after_cancel(job)
    def refresh_save_list(self, rows):
        for row in self.save_rows: row.destroy()
        self.save_rows.clear()
        for index, preview, deletable in rows:
            row = tk.Frame(self.saves_frame)
            row.pack(side="top", fill="x", expand=True, pady=5)
            tk.Button(row, text="✔️", command=lambda i=index: load_save(i)).pack(side="left", fill="both", expand=True)
            tk.Label(row, text=preview).pack(side="left", fill="both", expand=True)
            tk.Button(row, text="🗑️", command=lambda i=index: delete_save(i), state=tk.NORMAL if deletable else tk.DISABLED).pack(side="left", fill="both", expand=True)
            self.save_rows.append(row)
    def read_saves_text(self): return SAVE_FILE.read_text(encoding="utf-8") if SAVE_FILE.exists() else None
    def write_saves_text(self, text): SAVE_FILE.write_text(text, encoding="utf-8")
    def save_capacity(self, sample): return float("inf")  # A save file has no size limit
    def quit(self):
        save_current()
        self.root.destroy()
    def start(self): self.root.mainloop()

# =====================================================================
# 5. MAIN ENTRY POINT
# =====================================================================

class WebUI:
    def __getattr__(self, name):
        method = getattr(js.rtiUI, name)
        return lambda *args: method(*[to_js(a) for a in args])
    def after(self, ms, fn): return set_timeout(fn, ms)
    def cancel(self, job): clear_timeout(job)

ui = WebUI() if IN_BROWSER else DesktopUI()
ui.build([[[c.index for c in row_bronzes], silver.index if silver else None, silver.milestone_text if silver else None] for row_bronzes, silver in MEDAL_ROWS], len(achievements), [[a.bg_label, a.bg_file] for a in ACHIEVEMENTS], [*AUTO_INTERVAL_RANGE, AUTO_INTERVAL_MS])
reset_session()  # Draws every medal and applies the default theme
saves_text = ui.read_saves_text()
savestates[:] = [line.strip() for line in str(saves_text).splitlines() if line.strip()] if saves_text else []
refresh_stats()
ui.show_screen("settings")
update_main()
refresh_save_list()
schedule_tick()
ui.start()