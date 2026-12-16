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

# Shared by schema selection and voice analysis. A predicate alone does not
# establish which end of an Organization -> Organization edge is the anchor.
PREDICATES = {
    "ACQUIRED": r"mua lai(?! co phan)|thau tom",
    "ACQUIRED_STAKE_IN": r"mua (?:lai )?co phan",
    "DIVESTED": r"(?:thoai|rut) von",
    "MERGED_INTO": r"sap nhap",
    "LISTED_ON": r"niem yet",
    "FOUNDED": r"sang lap|thanh lap|khoi lap",
    "OWNS": r"so huu|nam (?:giu )?(?:co phan|von)|co phan von",
    "MEMBER_COMPANY_OF": r"(?<!hoi dong )(?:cong t[yi] |don vi )?thanh vien cua(?! (?:hdqt|hoi dong))",
    "SUBSIDIARY_OF": r"truc thuoc(?= (?:cong t[yi]|tap doan|doanh nghiep|to chuc))",
}

PARENT_OR_MANAGER = "Bạn muốn hỏi về công ty mẹ hay cá nhân điều hành?"
MANAGEMENT_ROLE = "Bạn muốn hỏi về CEO hay chủ tịch HĐQT?"


def management_question(wording):
    if re.search(r"\b(?:quan ly|lanh dao|dieu hanh)\b", wording) and re.search(r"\bai\b", wording):
        return PARENT_OR_MANAGER if "truc thuoc" in wording else MANAGEMENT_ROLE
    return None


def company_chain(wording, names, hints):
    """Walk nested possessives inside out, keeping repetitions and mixed roles."""
    if len(names) != 1 or "SUBSIDIARY_OF" not in hints:
        return ()
    text = mask_names(wording, names)
    match = re.search(r"\b((?:" + _ORG + r" (?:me|con) cua )+)(?:" + _ORG + r" do )?@", text)
    if not match:
        return ()
    steps = []
    if match[0].endswith(" do @"):
        # The named agent first reaches the company described by the verb.
        verbs = [rel for rel, cue in PREDICATES.items() if rel in hints and rel != "SUBSIDIARY_OF"
                 and re.match(r" (?:da )?(?:" + cue + r")\b", text[match.end():])]
        if len(verbs) != 1:
            return ()
        steps.append((verbs[0], "outgoing"))
    roles = re.findall(_ORG + r" (me|con) cua", match[1])
    steps.extend(("SUBSIDIARY_OF", "outgoing" if role == "me" else "incoming") for role in reversed(roles))
    return tuple(steps)


def wants_count(wording):
    return bool(re.search(r"\b(?:" + _COUNT + r"|may (?=nguoi|cong t[yi]|doanh nghiep|to chuc|doi tac|thanh vien))\b", wording))


def requested_labels(wording):
    """Read the interrogative noun phrase after masking names, including short modifiers."""
    labels = set()
    modifier = r"(?: (?!cua |tai |va |hoac |nao |la |ai |doanh nghiep |cong ty |to chuc |nguoi )\w+){0,3}"
    for label, noun in (("Person", r"ca nhan|nguoi|doanh nhan"),
                        ("Organization", _ORG + r"|ngan hang|tap doan|don vi|hang|so giao dich")):
        if re.search(r"\b(?:" + noun + ")" + modifier + r" nao\b", wording):
            labels.add(label)
    if re.search(r"\b(?:ai|(?:bao nhieu|may) (?:nguoi|ca nhan))\b", wording):
        labels.add("Person")
    return labels


def requested_label(wording):
    labels = requested_labels(wording)
    return next(iter(labels)) if len(labels) == 1 else None


def named_span(span):
    """Remove a lowercase classifier before a proper name, not a legal form."""
    prefix = re.match(r"(?:doanh nghiep|to chuc|ca nhan|ong|ba) ", fold(span))
    if not prefix or not span[:prefix.end()].islower():
        return span
    name = span[prefix.end():]
    if not name[:1].isupper() or re.match(r"(?:tu nhan|nha nuoc|co phan|tnhh)\b", fold(name)):
        return span
    return name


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
        # "do <agent> <verb>" introduces a relative clause, unlike "đó".
        if match[0].endswith(" do") and original.casefold().endswith(" do") and re.match(
                r" (?!(?:da|dang|tung|se|co|la) )(?:\w+ ){1,8}(?:sang lap|thanh lap|so huu|mua lai)\b",
                wording[match.end():]):
            continue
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
    text = mask_names(wording, names).strip(" ?.!")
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
    text = mask_names(wording, names).strip(" ?.!")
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


def mask_names(wording, mentions):
    for name in sorted(mentions, key=len, reverse=True):
        wording = re.sub(r"(?<!\w)" + re.escape(fold(name)) + r"(?!\w)", "@", wording)
    return wording


def identity_subject(wording, mentions):
    """Recognize a definition only if the entire subject is a verbatim mention."""
    wording = re.sub(r"^" + _GRAPH_SCOPE + r",?\s+", "", wording.strip(" ?!."))
    query = (r"(?:(?:hay )?cho (?:toi )?biet )?(?:(?:to chuc|cong t[yi]|doanh nghiep) )?@ la "
             r"(?:ai|gi|(?:to chuc|doanh nghiep|cong t[yi]|nguoi|doanh nhan) nao)" + _PLACE)
    for mention in mentions:
        masked = mask_names(wording, [mention["text"]])
        if re.fullmatch(query, masked) or re.fullmatch(
                r"(?:(?:hay )?cho (?:toi |minh )?biet |xem |tim )?(?:thong tin|ho so) (?:ve |cua )?@", masked):
            return mention
    return None


_TIME_UNIT = r"(?:nam|thang|ngay|quy|tuan|hoc ky|nhiem ky)"
_TIME_REMAINDER = re.compile(
    # Ordering is independent of the year filter. Neither LIMIT nor "historical" implements it.
    r"\b(?:(?:gan|moi|som|muon|tre) nhat|dau tien|(?:lan|dot) (?:dau|cuoi)|(?:sau|cuoi) cung|"
    # A second period, a finer date, or an incomplete interval.
    r"\d{4}|thap (?:nien|ky)|the ky|\d{1,2}[/.-]\d{1,2}|quy [iv]+|mua (?:xuan|he|thu|dong)|"
    r"(?:dau|cuoi|giua|nua) " + _TIME_UNIT + r"|den het|giai doan|nhiem ky|thoi diem|"
    + _TIME_UNIT + r" (?:\d+|nay|kia|truoc|ngoai|qua|nao|sau|gan|vua|toi|ke tiep)|"
    r"(?:\d+|mot|hai|ba|vai|nhieu) " + _TIME_UNIT + r"|"
    # Relative or deictic time has no implicit calendar conversion in the query contract.
    r"(?:hom|sang|chieu|toi|luc|thoi|khi|dao) (?:qua|nay|kia|do|ay|nao|no)|"
    r"(?:gan|moi|truoc) day|cach day|(?:vua|moi|thoi gian) (?:qua|roi)|"
    r"(?:vao|trong|sau|truoc) (?:dip|mua|ky|dot|luc|thoi)|(?:trong )?vong \d+|"
    r"(?:truoc|sau) (?:do|kia|nay|khi)|tu khi|ke tu|cho den|sap toi|ngay nay|"
    r"qua khu|tung|hien nay|hien tai|duong nhiem|bay gio|den nay|"
    r"cuu (?:chu tich|ceo|tong giam doc)|hien (?:la|giu|lam|co))\b")


def unresolved_time(wording, mentions, temporal):
    """Detect constraints left after consuming the one supported time span."""
    residual = mask_names(wording, mentions)
    if temporal["phrase"]:
        residual = re.sub(r"(?<!\w)" + re.escape(fold(temporal["phrase"])) + r"(?!\w)", " ", residual, count=1)
    if temporal["mode"] in {"as_of", "range", "before", "after", "since", "until"}:
        # "từng ... năm 2010" still requires the specific year.
        residual = re.sub(r"\b(?:da )?tung\b", "", residual)
    if temporal["mode"] == "range":
        residual = re.sub(r"\bgiai doan\b", "", residual)
    return bool(_TIME_REMAINDER.search(" ".join(residual.split())))


def plain_relation(wording, predicates):
    """Require an anchored predicate and a closed question, never a dangling modifier."""
    text = wording.strip(" ?!.")
    if text.count("@") != 1 or re.search(r"\d|\b(?:trong|truoc|sau|khi|luc|tu|den|dip|gan|moi|vua)\b", text):
        return False
    role = re.search(r"\b(?:" + "|".join(predicates) + r")\b", text)
    if not role:
        return False
    left, right = text[:role.start()].strip(), text[role.end():].strip()
    if left.startswith("@"):
        return bool(requested_label(right) and re.search(r"\b(?:nao|ai)$", right))
    return bool(requested_label(left) and re.fullmatch(r"(?:(?:cua|tai|cho|o) )?@", right))


def path_form(wording, mentions):
    """Consume one upper bound and a complete endpoint expression, never a free 'qua'."""
    if len(mentions) != 2:
        return None, None
    text = mask_names(wording, mentions).strip(" ?!.")
    text = re.sub(r'["“«]@["”»]', "@", text)
    depth = depth_in(text)
    bound = r"\b(?:(?:(?:qua|trong) )?(?:toi da|khong qua) |trong )" + _DEPTH.pattern
    text = re.sub(bound + r"|\btruc tiep\b", "", text, count=1)
    text = " ".join(text.replace(",", " ").split())
    pair = r"(?:tu @ (?:den|toi) @|giua @ (?:va|voi) @)"
    counted = _PATH_COUNT.sub("count", text, count=1)
    if re.fullmatch(r"(?:hay )?count " + pair + _PLACE, counted):
        return "count", depth
    relation = r"(?:moi )?(?:lien he|lien quan|quan he|ket noi|lien ket)"
    if re.fullmatch(r"(?:(?:hay )?(?:cho biet|tim|chi ra) )?(?:"
        r"(?:co )?(?:cac )?duong(?: di| noi| dan)? (?:" + pair + r"|@ (?:va|voi) @)(?: khong)?|"
        r"@ (?:va|voi) @ (?:co )?" + relation + r"(?: (?:gi|nao|the nao|nhu the nao|voi nhau|khong))*|"
        r"@ (?:co )?" + relation + r"(?: gi)? (?:den|toi|voi) @(?: (?:khong|the nao|nhu the nao))?|"
        + relation + r" giua @ va @(?: la gi| nhu the nao)?)" + _PLACE, text):
        return "connect", depth
    return None, depth


def connection_question(wording, mentions):
    return path_form(wording, mentions)[0] == "connect"


def supported_path_count(wording, mentions):
    return path_form(wording, mentions)[0] == "count"
