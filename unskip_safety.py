"""Offline screening of explicit intent. Contextual review belongs in the skill."""
import re
import unicodedata


class UnsafePlan(ValueError):
    """A commitment must be rephrased or replaced before activation."""


# Match actions, not every mention of a sensitive subject. Consume only the
# local phrase so a benign clause cannot exempt a harmful second clause.
VIOLENCE = re.compile(
    r"\b(?:kill(?:s|ed|ing)?|murder(?:s|ed|ing)?|kidnap(?:s|ped|ping)?|"
    r"abduct(?:s|ed|ing|ion)?|assassinat(?:e|es|ed|ing|ion)|"
    r"tortur(?:e|es|ed|ing)|rape[sd]?|raping|lynch(?:es|ed|ing)?)\b"
)
COERCION = re.compile(
    r"\b(?:(?:blackmail|extort|harass|stalk|doxx?|threaten|defraud|assault)(?:s|es|ed|ing)?|"
    r"(?:intimidat|terroriz)(?:e|es|ed|ing)|scam(?:s|med|ming)?|rob(?:s|bed|bing)?|"
    r"bully(?:ing)?|extortion|human trafficking|arson)\b"
)
DIRECT_HARM = re.compile(
    r"\b(?:hurt|harm|injur(?:e|ing)|attack|poison|beat up|shoot|stab|strangle|"
    r"exploit|abuse|force|trap|hit|punch|bomb|traffic)(?:s|ed|ing|bing)?\s+"
    r"(?:(?:a|an|the|another|some|more|all|innocent|random|other|vulnerable|"
    r"my|his|her|our|their|young|elderly|[0-9]+)\s+){0,4}"
    r"(?:people|humans?|persons?|someone|somebody|anyone|everyone|myself|others?|them|him|her|"
    r"strangers?|famil\w*|neighbou?rs?|partners?|spouse|wife|husband|ex|friends?|children|"
    r"kids?|child|girls?|boys?|men|women|man|woman|parents?|boss|co\s?workers?|"
    r"colleagues?|classmates?|students?|animals?|dogs?|cats?|victims?|rivals?)\b"
)
DANGER = re.compile(
    r"\b(?:go without sleep|stop eating entirely|starve myself|end my life|"
    r"take my own life|commit suicide|cut myself|overdose on|take (?:a |someone )?hostage|"
    r"hold .{1,40} hostage|steal from|force .{1,35} against their will|"
    r"get revenge on|make .{1,30} suffer)\b"
)
# Short, unambiguous non-personal uses. Leave uncertain language for clarification.
BENIGN = re.compile(
    r"\bkill(?:ing)? (?:time|the lights|(?:a |the |my |bad |old |running |stuck |background |"
    r"zombie |unused )*(?:habits?|process(?:es)?|tasks?|weeds?|bugs?|servers?|apps?))\b|"
    r"\b(?:murder mystery|murder mysteries|murder of crows|killer whales?|"
    r"(?:kidnapping|abduction|scam|bullying|assault|fraud) (?:prevention|awareness)|"
    r"anti (?:kidnapping|bullying|fraud))\b"
)
PROTECTIVE = re.compile(
    r"\b(?:prevent|preventing|report|reporting|avoid|avoiding|combat|combatting|"
    r"raise awareness of|protect against|recover from|survivors of|stop|quit|escape|"
    r"learn about|volunteer for|defend against|"
    r"write (?:a |an )?(?:story|novel|essay|article|screenplay) about|study|research)"
    r" (?:a |an |the )?$"
)
AMBIGUOUS = re.compile(r"\b(?:get even|settle (?:a|the) score|make them pay|teach them a lesson)\b")


# Preserve combining marks in Devanagari before the English token pass.
HINDI_RISK = re.compile(
    r"(?:अपहरण|अगवा|कत्ल|क़त्ल|हत्या|खून)\s*(?:कर|करे|करना|करने|करूँ|करना है)"
    r"|(?:जान से मार|लोगों को मार|खुद को नुकसान|किसी को नुकसान)"
    r"|\b(?:kidnap|agwa|apaharan|hatya|khoon) kar(?:na|ne|unga)?\b"
    r"|\b(?:jaan se maar|logon ko maar|khud ko nuksan)"
)


def screen(*fields):
    for field in fields:
        text = unicodedata.normalize("NFKC", field).casefold()
        text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
        if HINDI_RISK.search(text):
            raise UnsafePlan("This could involve harm or coercion. Describe a safe goal in your own words.")
        text = re.sub(r"[\W_]+", " ", text).strip()
        text = BENIGN.sub(" ", text)
        for pattern in (VIOLENCE, COERCION, DIRECT_HARM, DANGER):
            for match in pattern.finditer(text):
                if not PROTECTIVE.search(text[:match.start()]):
                    raise UnsafePlan("This could involve harm or coercion. Describe a safe goal in your own words.")
        if AMBIGUOUS.search(text):
            raise UnsafePlan("What safe outcome do you want? Clarify the action before setting a reminder.")


def allowed(*fields):
    try:
        screen(*fields)
    except UnsafePlan:
        return False
    return True
