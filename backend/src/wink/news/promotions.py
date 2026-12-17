"""Tells news from shopping: deals, coupons, gift lists, and puzzle answers."""

import re

PROMOTION = re.compile(
    r"""
      \bdeals?: | \bdeals\ (and\ freebies|on|under|you)\b
    | \b(best|today'?s|gift|tech|holiday)\ ([\w-]+\ ){0,3}deals?\b
    | \b(coupons?|promo\ codes?)\b | \bon\ sale\b | \bprice\ drops?\b
    | \b(record|all-time)[- ]low\b | \blowest\ price\b | \bsave\ (up\ to\ )?[$£€]\d
    | \b(deep|big|huge)\ discounts?\b | [$£€]\d[\d,.]*\ off\b | \b\d+%\ off\b
    | \bdiscounted\b | \b(black\ friday|cyber\ monday|prime\ day)\b
    | \bgift\ (guides?|ideas?)\b | \bgifts\ (for|under|to)\b | \bstocking\ stuffers?\b
    | \b(wordle|connections|strands|quordle|crossword)\b.*\b(hints?|answers?)\b
    | \bhow\ to\ watch\b | \bwhere\ to\ buy\b
    | \bem\ (oferta|promoção)\b | \boferta\ relâmpago\b | \brecebe\ oferta\b | ^ofertas?\b
    | ^promoç(ão|ões)\b | \bcupo(m|ns)\b | \bmenor\ preço\b | \bpor\ menos\ de\ r\$
    | \bdesconto\ de\ (até\ )?(\d+%|r\$) | \b\d+%\ de\ desconto\b | \bonde\ (assistir|comprar)\b
    | ^oferta\b | \ben\ oferta\b | \brebajad[oa]s?\b | \bchollos?\b | \bregalos?\ (para|tecnol)
    | ^bons?\ plans?\b | \bcodes?\ promos?\b | \ben\ promo(tion)?\b | ^soldes\b
    | ^anzeige: | \b(blitz)?angebote?\b.*(amazon|€|euro) | \bim\ angebot\b | \breduziert\b
    | ^offert[ae]\b | \bin\ offerta\b | \bsconto\b | \b(minimo|prezzo)\ storico\b
    | セール | お買い得 | 割引 | 到手价 | 优惠券 | 好价 | 할인
    """,
    re.IGNORECASE | re.VERBOSE,
)


def is_promotion(title: str) -> bool:
    return bool(PROMOTION.search(title))
