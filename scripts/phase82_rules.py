"""Reviewed corrections for the frozen backend-baseline-474 snapshot only."""


def apply_rules(g):
    thao = "wp:en:67630733"
    vu = "wp:en:48995515"
    hdb = "wp:vi:438343"
    sovico = "mention:4a381419c7c249a23be40431"
    cfo = "mention:aa0f0111410e5eb7233c6722"
    emotiv = "wp:en:50965028"
    vinfast = "wp:en:58580928"

    # Page titles and excerpts below refer to archived observations, including
    # superseded officeholders. None of the edits establishes current tenure.
    for key, reason in {
        "1424714ac0ac1fc652ddd95c": "President of Vietnam, 2011–2016.",
        "5fc699d9f5b4976da46f630b": "President of Vietnam, 2006–2011.",
        "4e3d2535419213c3ebf96216": "President of the Da Nang People's Committee.",
        "280f9cd24e885e2142faf05c": "City committee chair; the passage names Mai Chí Thọ.",
        "b659dd35c6308839b6ef3558": "Owner field names the municipal People's Committee. This is a public body.",
        "c823080a3027fc01fb8b3617": "Government office held by Vũ Đình Huỳnh; Hồ Chí Minh is mentioned as his superior.",
        "70335dcb98042e666ad723d7": "Two broadcasters founded the company. The city is part of a broadcaster's name.",
        "e728b1f53396ad86ac939f41": "Infobox points to an article section. It supplies no subsidiary name.",
        "8ee616f63cf8d06bc58ab125": "Multi-owner parent field does not establish individual control.",
        "bf6a2bac520e2bf4ad53de0c": "Multi-owner parent field does not establish individual control.",
        "92b3bda2be16d7ddcc7419b2": "Gérald Marie's biography describes the European division presidency only.",
    }.items():
        g.replace(key, [], reason)

    tiec = g.mention("Ngô Xuân Tiệc", "Person", "mention:b15a166591bb0191f8657964",
                     "ev:ff758c304f3b67a7ac877d96", local=True)
    g.redirect("056bd5fe5f5ab4fbd458ce34", "source", tiec,
               "The sentence identifies the resident of HCMC as Ngô Xuân Tiệc and names his CEO role. HCMC occurs in his address.")
    g.redirect("894462a0a55c811dffb0317b", "source", "wp:en:68971841",
               "Bùi Thành Nhơn's biography and the existing named founder observation identify him.")
    g.redirect("5dd04aa76b70e959ca325aa6", "target", "wp:en:14551237",
               "The signing sentence pairs Nguyễn Thị Phương Thảo with Vietjet and Ray Conner with Boeing.")
    for key in ("fb94440de97ccf500eebd952", "fc850169c7860b0a0bc468c8"):
        g.redirect(key, "source", thao, "She refers to Lê Hoàng Diệp Thảo in her biography. Her spouse is named separately.")
    for key in ("12a2b703d0c9374a2e2e8855", "5a7de3f12e6fcd61c6f493fc"):
        g.redirect(key, "source", vu, "He refers to Đặng Lê Nguyên Vũ. His spouse appears in a parenthetical about co-founding.")
    g.add_from("e1a1b4fd6a06f419f1002c92", relation="FOUNDED",
               reason="Her biography explicitly says founder and CEO of King Coffee.")
    g.redirect("28947707a6be83f37065662c", "source", "mention:2d8b23799c23af22b5cb7ab8",
               "Techcombank founder field links Hoàng Quang Vinh. The singer's page names Trần Quang Vinh.")
    g.redirect("e1ba96618ccb0b9b068fe722", "source", "mention:634a021bc740bf6e3435d80e",
               "The linked name and SHB's own leadership list agree on Đỗ Quang Vinh.")
    g.rename(cfo, "Nguyễn Thị Lan Anh", ["Nguyen Thị Lan Anh"])
    g.observe(cfo, "Nguyễn Thị Lan Anh", vinfast, "ev:c68fb839a710c84b87b40d7b")
    g.redirect("476840242e534a9161c27bca", "source", cfo,
               "Two revisions of VinFast's CFO field differ only in the spelling of Nguyễn. Neither identifies the journalist.")
    deluca = "mention:0d4758ff8fb63b917cc6d52f"
    g.merge("mention:c9d4aaf38d1ed4f1ccf8f460", deluca, "VinFast links [[James Benjamin DeLuca|James Deluca]].")
    g.merge("mention:baebb42b2bbb516f16ffd16f", deluca,
            "VinFast revision 874764285 names Jim DeLuca as CEO and James DeLuca as general director in the 2018 caption.")
    g.merge("mention:34441bfe5f98223e79131d80", "wp:en:33158192",
            "The founder field links Dang Thi Hoang Yen. Mme. is an honorific.", keep_aliases=False)
    g.merge("mention:1342ef9cdcfab670c2da6e84", hdb, "HDBank appears in the legal-name node's sourced alias.")
    g.merge("mention:0d944affc9ebd23bf9621130", "wp:en:47365548",
            "FPT Software revision 746169389 directly links [[FPT Group|FPT Corporation]].")
    g.merge("mention:8722512e1ff5b93c4a257787", "mention:87ba4e8b70c421987b588eac",
            "The Vingroup CEO list puts the period outside the Nguyễn Việt Quang wikilink.", keep_aliases=False)
    g.redirect("9fbffe28e05ca94639b90939", "target", hdb,
               "Phó Chủ tịch thường trực HĐQT is the title. The organization link is HDBank.")
    g.split("be719be6cbadbd8d44edb063", "source", [sovico, hdb],
            "The ownership sentence lists Sovico Holdings and HDBank separately, without percentages.")
    acb = "wp:en:6596165"
    subsidiaries = [g.mention(name, "Organization", acb, "ev:f0f204e8a9a9588603ee8e6f")
                    for name in ("ACB Securities", "ACB Leasing", "ACB Real Estate")]
    g.split("16d419ffb3fac9a8fec25507", "source", subsidiaries,
            "The ACB subsidiaries field enumerates three distinctly named companies.")
    dairy = "mention:9136052e694f47d352244380"
    for old in ("mention:6107579b176ba377d2b521f1", "mention:869680ddb13aaee37642d041"):
        g.merge(old, dairy, "Vinamilk lists the same legal name, plant and Angkormilk brand across revisions.", keep_aliases=False)
    g.rename(dairy, "Angkor Dairy Products Co., LTD", [])
    avg = "mention:a53bc06de5d622db47c2d72f"
    g.merge("mention:2ecb594933debfc2bd861d64", avg,
            "The AVG company article supplies its full name and abbreviation; both chair records name Phạm Nhật Vũ.", keep_aliases=False)
    g.rename(avg, "Công ty Cổ phần Nghe nhìn Toàn cầu", ["AVG"])
    g.rename("mention:3958e9d235995fdd46de8a19", "Công ty Cổ phần cà phê hòa tan Trung Nguyên", [])
    for key in ("4ada14c7e01744be2c872d85", "6a4b59153acc794845010460"):
        g.redirect(key, "target", "wp:en:18019917", "HĐTV identifies the council of MobiFone in the chair title.")

    # Explicit footprint for this reviewed foreign company. Keep the basis and
    # revision with the node; do not infer the founder's nationality.
    g.scope_from_revision(emotiv, "en", 50965028, 1359502921,
                          "with facilities in [[Sydney]], [[Hanoi]] and [[Ho Chi Minh City]]")
    founder = "ev:9a96d979fa704c442fd28f7a"
    geoff = g.mention("Geoff Mackellar", "Person", emotiv, founder)
    g.add_from("fec94aa6e4d7a12a14c4a52a", source=geoff, evidence=[founder],
               reason="Emotiv lists Tan Le and Geoff Mackellar in founder. Emotiv Systems is separately described.")
