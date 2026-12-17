"""The words every story uses, by language: they say nothing about what it tells."""

WITHOUT_SPACES = ("ja", "zh")  # between their words

COMMON = {
    language: frozenset(words.split())
    for language, words in {
        "en": """
            a about after all also am an and any are as at be been before being best
            but by can could day did do does down during even first for from get
            gets had has have he her here his how i if in into is it its just last
            like make makes many may more most much my new next no not now of off on
            one only or other our out over own says say said see she should so some
            still such take than that the their them then there these they this
            those through time to today too two under up us use used users uses
            using very want was way we week well were what when where which while
            who why will with would year years yet you your""",
        "pt": """
            a agora ainda alem algo ano anos antes ao aos apos aqui as ate cada com
            como contra da das de dela dele deles depois desde dia diz do dos e ela
            ele eles em enquanto entre era essa esse esta estao estar este eu faz
            fazer foi foram ha hoje isso ja la mais mas mesmo meu muito na nao nas
            nem no nos nova novas novo novos num numa o onde os ou para pela pelas
            pelo pelos pode podem por porque qual quando que quem quer se sem ser
            sera seu seus so sobre sua suas tambem tem ter toda todas todo todos
            tudo um uma usar uso vai vao veja voce""",
        "es": """
            a ahora al ano anos antes asi aun cada como con contra cual cuando de
            del desde despues dia donde dos el ella en entre era es esa ese eso esta
            estan estar este esto estos fue ha hace hacer han hasta hay hoy la las
            le lo los mas mejor mi muy nada ni no nos nueva nuevas nuevo nuevos o
            otra otro para pero por porque puede pueden que quien se segun ser si
            sin sobre son su sus tambien te tiene todo todos tras tu un una unas uno
            unos usar va y ya""",
        "fr": """
            a apre au aussi aux avec bien ce cela ces cet cette chez comme comment
            dans de des deux dont du elle elles en encore entre est et etre eux fait
            faire il ils je la le les leur leurs mai meme mise moin ne nous nouveau
            nouveaux nouvel nouvelle on ont ou par pas peut plus pour pourquoi qu
            quand que qui sa san sans se selon ses son sont sous sur tout tous tres
            un une va vers voici vos votre vous""",
        "de": """
            ab aber alle als am an auch auf aus bei beim bis da damit dann das dem
            den der des die diese dieser doch durch ein eine einem einen einer es
            fur gegen gibt hat ich ihr ihre im in ist jetzt kann kein keine konnen
            man mehr mit nach neu neue neuen neuer neues nicht noch nun nur ob oder
            schon sein seine sich sie sind so soll uber um und uns unter vom von vor
            war warum was weiter wenn werden wie wieder will wir wird wurde zu zum
            zur""",
        "it": """
            a agli ai al alla alle allo anche ancora anno anni che chi ci come con
            contro cosa cui da dai dal dalla degli dei del della delle di dopo dove
            due e ecco ed era essere fa gli ha hanno i il in io la le lo ma meglio
            nei nel nella no non nuova nuove nuovi nuovo o oggi ogni ora per perche
            piu poi puo quando quanto quello questa questo se senza si solo sono sta
            su sul sulla tra tutte tutti tutto un una uno""",
    }.items()
}
