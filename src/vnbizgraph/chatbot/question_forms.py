"""Surface constraints that must survive interpretation of a Vietnamese question."""
import re
import unicodedata


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
                   if not unicodedata.combining(c))


_COUNT = r"(?:dem(?: so luong| tong so| so)?|(?:co )?bao nhieu|(?:tong )?so luong|tong so)"
_GRAPH_SCOPE = r"(?:trong|cua|tren)\s+(?:toan bo |toan )?(?:mang(?: luoi)?|do thi)(?: doanh nghiep| doanh nhan)?(?: nay)?"
_PLACE = rf"(?:\s+{_GRAPH_SCOPE})?"
_CLASS = {"nguoi": "Person", "doanh nhan": "Person", "to chuc": "Organization",
          "doanh nghiep": "Organization", "cong ty": "Organization", "cong ti": "Organization"}
_ORG = r"(?:to chuc|doanh nghiep|cong t[yi])"
_DETERMINER = r"(?:mot|cac|nhung)"
_INDEFINITE_ORG = rf"(?:{_DETERMINER} {_ORG}|(?:{_DETERMINER} )?{_ORG} (?:khac|bat ky|bat ki|nao do))"
_OWNERSHIP_ROLE = rf"(?:{_ORG} (?:la|dong vai tro) )?cong t[yi] (me|con)"


def population(question, labels, cues):
    """Parse a complete global count; an extra name or modifier prevents a match."""
    wording = re.sub(r"^" + _GRAPH_SCOPE + r",?\s+", "", fold(question).strip(" ?.!"))
    prefix = r"(?:hay )?" + _COUNT + r"\s+(?:(?:cac|nhung)\s+)?"
    # These modifiers describe the count or its data source; a named binding,
    # date or additional predicate must still prevent a global match.
    suffix = r"(?:\s+(?:khac nhau|phan biet|rieng biet))?(?:\s+(?:duoc ghi nhan|duoc thong ke|co mat))?" + _PLACE
    types = {fold(label): label for label in labels}
    typed = re.fullmatch(prefix + r"(?:nut|thuc the)(?:\s+(?:thuoc |co )?(?:loai|nhan|kieu))?\s+("
                         + "|".join(map(re.escape, types)) + ")" + suffix, wording)
    if typed:
        return types[typed[1]], []
    group = re.fullmatch(prefix + r"(.+?)" + suffix, wording)
    if group:
        subject = group[1]
        if subject in _CLASS:
            return _CLASS[subject], []
        if "SUBSIDIARY_OF" in cues and re.fullmatch(
                _OWNERSHIP_ROLE + rf"(?: cua {_INDEFINITE_ORG})?", subject):
            return "Organization", ["SUBSIDIARY_OF"]
        for rel, pattern in cues.items():
            if re.fullmatch(pattern, subject):
                return ("Organization" if subject.startswith(("cong ty ", "cong ti ")) else None), [rel]
    return None


def references(question):
    """Return verbatim referential spans and their grammatical number."""
    wording = fold(question)
    pattern = (r"\b(?:(?:(?:cac|nhung) )?(?:ong|ba|anh|chi|nguoi|doanh nghiep|cong t[yi]|to chuc)"
               r" (?:ay|do|nay)|(?:bon|nhom) ho|ca hai(?: nguoi)?|chung (?:ho|no)|"
               r"(?:ho|no|chung)(?=\s+(?:dang|da|se|la|co|giu|thuoc|lam|cung|tung|sang lap|so huu|lien quan)\b|[?!.]*$))\b")
    result = []
    for match in re.finditer(pattern, wording):
        original = question[match.start():match.end()]
        # Distinguish Vietnamese họ from the surname Hồ and from Họ in a full name.
        if match[0] == "ho" and original.casefold() not in ("họ", "ho"):
            continue
        if match[0] == "chung" and original.casefold() not in ("chúng", "chung"):
            continue
        plural = match[0].split()[0] in {"cac", "nhung", "bon", "nhom", "ca", "chung", "ho"}
        result.append({"text": original, "number": "plural" if plural else "singular"})
    return result


def names_company_owner(wording):
    binding = re.search(r"\bcong t[yi] (?:me|con) (cua\b.*)", wording.strip(" ?!."))
    return bool(binding and not re.fullmatch(_GRAPH_SCOPE, binding[1])
                and not population(wording, (), {"SUBSIDIARY_OF": r"cong t[yi] (?:me|con)"}))


def ownership_count_role(wording):
    match = re.search(r"\b" + _COUNT + r"\s+(?:(?:cac|nhung) )?" + _OWNERSHIP_ROLE + r"\b", wording)
    return match[1] if match else None


def shared_question(wording, names):
    """Only recognize a complete shared-neighbour question with two named endpoints."""
    if len(names) != 2:
        return None
    text = _mask_names(wording, names).strip(" ?.!")
    pair = r"(?:ca )?@ (?:va|voi) @"
    if re.fullmatch(r"(?:ai (?:da |tung )?(?:cung )?(?:sang lap|thanh lap) " + pair
                    + r"|(?:ai la )?(?:nha|nguoi) sang lap chung cua " + pair
                    + r"(?: la ai)?|" + pair + r" co chung (?:nha|nguoi) sang lap nao)", text):
        return "founder"
    if re.fullmatch(pair + r" (?:da |tung )?cung (?:sang lap|thanh lap) " + _ORG + r" nao", text):
        return "founded_organization"
    if re.fullmatch(pair + r" (?:da |tung )?cung (?:lam viec|giu chuc vu) (?:tai|o) " + _ORG + r" nao", text):
        return "affiliation"
    return None


def discovery_depth(wording, names):
    if len(names) != 1:
        return None
    text = _mask_names(wording, names).strip(" ?.!")
    if re.fullmatch(r"(?:@ (?:co lien he|lien quan|ket noi) (?:den |voi )?(?:ai|nhung (?:thuc the|to chuc|nguoi) nao)"
                    r"|(?:tim|kham pha) (?:cac )?(?:moi )?(?:quan he|lien ket) (?:tu|cua) @)"
                    r" (?:trong |qua )?(?:toi da )?" + _DEPTH.pattern, text):
        return depth_in(text)
    return None


_PATH_COUNT = re.compile(r"\b" + _COUNT + r"\s+(?:(?:cac|nhung) )?(?:con )?duong (?:di|dan)\b")
_DEPTH = re.compile(r"\b(\d+|mot|hai|ba|bon|nam)\s+(?:buoc|chang|hop)\b")
_NUMBERS = {"mot": 1, "hai": 2, "ba": 3, "bon": 4, "nam": 5}


def path_count(wording):
    return bool(_PATH_COUNT.search(wording))


def depth_in(wording):
    match = _DEPTH.search(wording)
    if match:
        return int(match[1]) if match[1].isdigit() else _NUMBERS[match[1]]
    return 1 if re.search(r"\btruc tiep\b", wording) else None


def _mask_names(wording, mentions):
    for name in sorted(mentions, key=len, reverse=True):
        wording = re.sub(r"(?<!\w)" + re.escape(fold(name)) + r"(?!\w)", "@", wording)
    return wording


def identity_subject(wording, mentions):
    """Recognize a definition only if the entire subject is a verbatim mention."""
    wording = re.sub(r"^" + _GRAPH_SCOPE + r",?\s+", "", wording.strip(" ?!."))
    query = (r"(?:(?:hay )?cho (?:toi )?biet )?(?:(?:to chuc|cong t[yi]|doanh nghiep) )?@ la "
             r"(?:ai|gi|(?:to chuc|doanh nghiep|cong t[yi]|nguoi|doanh nhan) nao)" + _PLACE)
    for mention in mentions:
        if re.fullmatch(query, _mask_names(wording, [mention["text"]])):
            return mention
    return None


def has_unparsed_past_time(wording, mentions, temporal):
    # A past marker cannot discard a second, narrower date requirement.
    residual = _mask_names(wording, mentions)
    if not re.search(r"\b(?:tung|truoc day)\b", residual):
        return False
    if temporal["mode"] != "historical" and temporal["phrase"]:
        residual = residual.replace(fold(temporal["phrase"]), "", 1)
    unit = r"(?:nam|thang|ngay|quy|tuan)"
    return bool(re.search(r"\b(?:\d{4}|thap (?:nien|ky)|the ky|hom qua|gan day|gan nhat|cach day|"
                          + unit + r" (?:\d+|nay|kia|truoc|ngoai|qua|nao)|(?:\d+|mot|hai|ba) " + unit + r")\b",
                          residual))


def connection_question(wording, mentions):
    if len(mentions) != 2:
        return False
    text = _mask_names(wording, mentions).strip(" ?!.")
    text = re.sub(r"\b(?:truc tiep|(?:toi da |khong qua )?(?:\d+|mot|hai|ba|bon) buoc)\b", "", text)
    text = " ".join(text.split())
    relation = r"(?:moi )?(?:lien he|lien quan|quan he|ket noi|lien ket)"
    return bool(re.fullmatch(r"(?:cho biet |hay cho biet )?(?:"
        r"@ (?:va|voi) @ (?:co )?" + relation + r"(?: (?:gi|nao|the nao|nhu the nao|voi nhau|khong))*|"
        r"@ (?:co )?" + relation + r"(?: gi)? (?:den|toi|voi) @(?: (?:khong|the nao|nhu the nao))?|"
        + relation + r" giua @ va @(?: la gi| nhu the nao)?)" + _PLACE, text))


def supported_path_count(wording, mentions):
    """Only unrestricted, bounded trails between two named endpoints in either direction."""
    text = _mask_names(wording, mentions).strip(" ?!.")
    text = _PATH_COUNT.sub("count", text, count=1)
    text = re.sub(r"\b(?:(?:trong )?(?:toi da |khong qua )?|trong )" + _DEPTH.pattern, "", text)
    return bool(re.fullmatch(r"(?:hay )?count (?:tu @ (?:den|toi) @|giua @ (?:va|voi) @)" + _PLACE,
                             " ".join(text.split())))
