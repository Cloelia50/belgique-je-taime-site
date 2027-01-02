"""Checks for the public session selector and reviewed calendar fixes."""
from public_contract import digest, check_item


def check_page(page):
    # The selector, calendar download and share button must use the same session.
    for snippet in ("function sessionKey(d)", "function byOuting(rows)",
                    "function timeChoices(o)", "data-sid=", "op.getAttribute('data-sid')"):
        if snippet not in page:
            raise ValueError("Sélecteur de séance Activikids absent")
    if page.count("sessionKey(x)===b.getAttribute('data-sid')") != 2:
        raise ValueError("Vérifier le partage et le calendrier Activikids")


def reviewed_venue(events, batch):
    # https://surmars.be/programme/categories/jeune-public
    # https://shop.infinitix.be/SURMARSBE_INF/S/65956B3D-7AA7-D2FD-6211-9C9EAD4EBE9F/?d=4BC96B86-0F63-AE67-55B7-2E569786E8E6
    # Only for the checked programme, never overwrite a later edition.
    if batch != "6557fb23461442a944a520401ebf9f5a0c6e0c4c4ab0850b87afc7108cb90e15":
        return
    uid = "EVT-BJT-FAM-2701-FEU"
    before = "b5145a446e504da045a6a6d1357c7729058d75fca0fa77803cda199452012a7f"
    after = "4de9d3e81b0b10c70fa10fb66d6b3cbff65afb19c496f9ca1a91aeb1ff49d419"
    old = events[uid]
    if digest(old) == after:
        return
    if digest(old) != before:
        raise ValueError("Revoir le lieu du spectacle à Mons")
    venue = dict(lieu="Théâtre le Manège · Grande salle", adr="Rue des Passages 1, 7000 Mons")
    session, = old["ed"]
    corrected = {**old, **venue, "publication_history":[old],
                 "ed":[{**session, **venue, "publication_history":[session]}]}
    check_item({"engine":"ACTIVIKIDS", "record":corrected, "previous":before}, "agenda")
    if digest(corrected) != after:
        raise ValueError("Salle différente du programme de Mons")
    events[uid] = corrected
