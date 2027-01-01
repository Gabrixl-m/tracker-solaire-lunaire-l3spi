' ===========================================================================================
'  CONSTRUIRE_PIECES : construit dans SolidWorks les pieces imprimees du tracker solaire,
'  avec de vraies esquisses cotees et un arbre de creation, puis verifie chaque piece.
'
'  Pour la lancer : Outils > Macro > Executer, choisir ce fichier.
'  Les pieces (.SLDPRT) et le rapport sont ecrits dans le dossier "Pieces SolidWorks",
'  a cote de ce fichier.
'
'  Ce fichier est ecrit par scripts/solidworks/macro.py : ne pas le modifier a la main,
'  sauf les reglages ci-dessous. Il n'y a aucun accent, pour que SolidWorks le lise partout.
'
'  SolidWorks lance le dernier sous-programme sans argument : ce doit etre main, a la fin du
'  fichier. Tous les autres ont donc au moins un argument.
' ===========================================================================================
Option Explicit

' --- Reglages -------------------------------------------------------------------------------
Const AVEC_COTES = True           ' relations et cotes dans toutes les esquisses
Const AVEC_EQUATIONS = True       ' variables globales, et cotes liees entre elles
Const EXPORTER_STEP = True        ' ecrit aussi chaque piece en STEP, pour la comparer ailleurs
Const GARDER_OUVERTES = False     ' laisse les pieces ouvertes a la fin
Const DOSSIER_SORTIE = "Pieces SolidWorks"

Const NB_PIECES = 0               ' ecrit par macro.py
Const VERSION = 3

' --- SolidWorks -----------------------------------------------------------------------------
Dim swApp As Object               ' SolidWorks
Dim Maths As Object               ' ses outils de calcul de coordonnees
Dim Doc As Object                 ' la piece en cours
Dim PlanBase(2) As Object         ' plans de base normaux a X, a Y et a Z
Dim AxeRef(2) As Object           ' axes de reference X, Y et Z, crees au besoin
Dim Origine As Object             ' point d'origine
Dim NomOrigine As String, MemoOrigine As Long      ' la facon de le designer qui a marche

' --- Esquisse en cours ----------------------------------------------------------------------
Dim Esq As Object, EsqFeat As Object
Dim EsqNom As String, EsqAxe As Long, EsqH As Double, IU As Long, IV As Long
Dim EsqFermee As Boolean, EsqSoudee As Boolean
Dim RepO(2) As Double, RepM(2, 2) As Double        ' coordonnees du modele -> de l'esquisse
Dim TexteReperes As String
Dim NbSeg As Long, SegAxe As Object
Dim SegObj(400) As Object, SegGenre(400) As String
Dim SegU1(400) As Double, SegV1(400) As Double, SegU2(400) As Double, SegV2(400) As Double
Dim SegCU(400) As Double, SegCV(400) As Double, SegR(400) As Double
Dim NbPts As Long, PtObj() As Object, PtX() As Double, PtY() As Double
Dim BordU0 As Double, BordU1 As Double, BordV0 As Double, BordV1 As Double, NbCotesU As Long, NbCotesV As Long

' --- Fonctions ------------------------------------------------------------------------------
Dim Nouvelle As Object            ' derniere fonction creee
Dim NbFon As Long, FonNom(120) As String, FonObj(120) As Object
Dim Memo(31) As Long              ' sens d'extrusion qui ont marche, par cas
Dim MemoHelice As Long, MemoSens As Long
Dim CercleFeat As Object, HelH As Double, HelPas As Double
Dim NbSections As Long, SecNom(9) As String, SecObj(9) As Object, SecP(9, 2) As Double

' --- Mesures : volume (mm3), moments (mm4), surface (mm2) ------------------------------------
Dim MV As Double, MX As Double, MY As Double, MZ As Double, MA As Double      ' mesures
Dim PV As Double, PX As Double, PY As Double, PZ As Double                    ' mesures, fonction precedente
Dim AV As Double, AX As Double, AY As Double, AZ As Double                    ' attendus
Dim QV As Double, QX As Double, QY As Double, QZ As Double                    ' attendus, fonction precedente
Dim NbTest As Long, TestX(400) As Double, TestY(400) As Double, TestZ(400) As Double
Dim BV As Double, BX As Double, BYY As Double, BZ As Double, BA As Double     ' bilan attendu

' --- Equations ------------------------------------------------------------------------------
Dim NbEq As Long, EqTexte(400) As String

' --- Rapport --------------------------------------------------------------------------------
Dim Dossier As String, NomPiece As String, TitrePiece As String, QuantitePiece As Long, NumeroPiece As Long
Dim ModeCotes As Boolean, ModeEquations As Boolean
Dim NbCotesOk As Long, NbCotesKo As Long, NbRelKo As Long, RelRatees As Long
Dim NbEsq As Long, NbEsqFixes As Long, NbEcarts As Long
Dim Reussie As Boolean, Constat As String, Alertes As String
Dim Geste As String, Essais As String, RelNoms As String      ' pour expliquer un echec : derniere commande, essais de la fonction, relations refusees
Dim NbErreurs As Long, NbAlertes As Long, Examen As Boolean, MemoDistance As Long
Dim Ecrite As String, NbNonEcrites As Long         ' fichier de la piece en cours, s'il vient d'etre ecrit ; fichiers impossibles a ecrire
Dim Prefs(5) As Boolean

' ===========================================================================================
'  CONDUITE
' ===========================================================================================
Private Function Menu(ByVal nb As Long) As String
    Dim i As Long, s As String
    s = "Quelle piece construire ? Un numero, ou TOUT (ou 3-7 pour plusieurs)." & Chr(13) & "Commence par la 1, c'est la plus simple." & Chr(13) & Chr(13)
    For i = 1 To nb
        s = s & i & " " & NomDePiece(i) & IIf(i Mod 2 = 0, Chr(13), "   ")
    Next
    Menu = s
End Function

' Une piece : avec cotes et equations ; en cas de souci, une deuxieme fois sans elles, pour avoir au moins la forme exacte.
Private Function ConstruirePiece(ByVal i As Long) As Boolean
    Dim essai As Long
    Ecrite = ""
    For essai = 0 To 1
        ModeCotes = AVEC_COTES And (essai = 0)
        ModeEquations = AVEC_EQUATIONS And (essai = 0)
        Tenter i
        If Reussie Then Exit For
        If Not (AVEC_COTES Or AVEC_EQUATIONS) Then Exit For
        If essai = 0 Then Journal "        deuxieme essai, sans cotes ni equations"
    Next
    ConstruirePiece = Reussie
End Function

Private Sub Tenter(ByVal i As Long)
    On Error GoTo Souci
    Reussie = False
    Constat = ""
    Alertes = ""
    NbAlertes = 0: NbErreurs = 0
    Geste = "": Essais = ""
    AppelerPiece i
    Exit Sub
Souci:
    Constat = "ERREUR " & Err.Number & " : " & Err.Description & " (fonction " & EsqNom & ", commande " & Geste & ")"
    Resume Suite
Suite:
    On Error Resume Next
    Reussie = False
    Journal "ECART   " & NumeroPiece & " " & NomPiece & " : " & Constat & Alertes
    If Not Doc Is Nothing Then
        If Not GARDER_OUVERTES Then swApp.CloseDoc Doc.GetTitle()
    End If
    Set Doc = Nothing
End Sub

' ===========================================================================================
'  DOSSIER, RAPPORT ET PREFERENCES
' ===========================================================================================
Private Sub PreparerDossier(ByVal nom As String)
    Dim racine As String, k As Long
    On Error Resume Next
    racine = swApp.GetCurrentMacroPathName()
    k = InStrRev(racine, "\")
    If k > 0 Then racine = Left(racine, k - 1) Else racine = ""
    If racine = "" Then racine = Environ("USERPROFILE") & "\Documents"
    Dossier = racine & "\" & nom
    If Not DossierPret(Dossier) Then
        Dossier = Environ("USERPROFILE") & "\Documents\" & nom     ' dossier protege : on ecrit dans Documents
        DossierPret Dossier
    End If
End Sub

Private Function DossierPret(ByVal chemin As String) As Boolean
    Dim n As Long
    On Error Resume Next
    If Dir(chemin, 16) = "" Then MkDir chemin
    Err.Clear
    n = FreeFile
    Open chemin & "\Rapport.txt" For Append As #n
    DossierPret = (Err.Number = 0)
    Close #n
End Function

Private Sub Journal(ByVal texte As String)
    Dim n As Long
    On Error Resume Next
    n = FreeFile
    Open Dossier & "\Rapport.txt" For Append As #n
    Print #n, texte
    Close #n
End Sub

' Pendant la construction : pas de fenetre qui demande la valeur d'une cote, pas de message a chaque reconstruction.
Private Sub Preferences(ByVal debut As Boolean)
    Dim num As Variant, voulu As Variant, i As Long
    On Error Resume Next
    num = Array(10, 100, 101, 77, 329)             ' valeur a la creation, cote en trop, cote pilotee, erreurs, avertissements
    voulu = Array(False, False, True, False, False)
    For i = 0 To 4
        If debut Then
            Prefs(i) = swApp.GetUserPreferenceToggle(num(i))
            swApp.SetUserPreferenceToggle num(i), voulu(i)
        Else
            swApp.SetUserPreferenceToggle num(i), Prefs(i)
        End If
    Next
End Sub

' ===========================================================================================
'  DEBUT ET FIN D'UNE PIECE
' ===========================================================================================
Private Sub Debut(ByVal numero As Long, ByVal nom As String, ByVal titre As String, ByVal quantite As Long)
    Dim f As Object, modele As String, n As Long, v As Variant
    NomPiece = nom: TitrePiece = titre: QuantitePiece = quantite: NumeroPiece = numero
    EsqNom = "debut": NbFon = 0: NbTest = 0: NbEq = 0: NbSections = 0
    NbCotesOk = 0: NbCotesKo = 0: NbRelKo = 0: NbEsq = 0: NbEsqFixes = 0: NbEcarts = 0
    PV = 0: PX = 0: PY = 0: PZ = 0: QV = 0: QX = 0: QY = 0: QZ = 0
    Set Doc = Nothing
    Geste = "NewDocument"
    modele = swApp.GetUserPreferenceStringValue(8)                ' modele de piece par defaut
    If modele <> "" Then Set Doc = swApp.NewDocument(modele, 0, 0, 0)
    If Doc Is Nothing Then Set Doc = swApp.NewPart()
    If Doc Is Nothing Then Err.Raise 1001, , "SolidWorks n'a pas pu creer de piece (modele de piece par defaut absent ?)"
    On Error Resume Next
    Doc.Extension.SetUserPreferenceInteger 263, 0, 5              ' unites : mm, g, s
    Doc.Extension.SetUserPreferenceDouble 7, 0, 1270              ' masse volumique du PETG, kg/m3
    On Error GoTo 0
    Set AxeRef(0) = Nothing: Set AxeRef(1) = Nothing: Set AxeRef(2) = Nothing
    Set Origine = Nothing
    n = 0
    Geste = "plans de base"
    Set f = Doc.FirstFeature()
    Do While Not f Is Nothing
        If f.GetTypeName2() = "RefPlane" And n < 3 Then           ' dans l'ordre : face (normal a Z), dessus (Y), droite (X)
            Set PlanBase(2 - n) = f
            n = n + 1
        ElseIf f.GetTypeName2() = "OriginProfileFeature" Then
            NomOrigine = f.Name
            On Error Resume Next                                  ' sinon, elle se designera autrement : voir Choisir
            v = f.GetSpecificFeature2().GetSketchPoints2()
            Set Origine = v(0)
            On Error GoTo 0
        End If
        Set f = f.GetNextFeature()
    Loop
    If n < 3 Then Err.Raise 1002, , "plans de base introuvables"
    VerifierPlans 3
End Sub

' Les trois plans sont-ils bien normaux a Z, Y et X ? Sinon on les reclasse.
Private Sub VerifierPlans(ByVal nb As Long)
    Dim p(2) As Object, i As Long, k As Long
    For i = 0 To nb - 1
        Set p(i) = PlanBase(i)
    Next
    For i = 0 To nb - 1
        Doc.ClearSelection2 True
        p(i).Select2 False, 0
        Doc.SketchManager.InsertSketch True
        Set Esq = Doc.SketchManager.ActiveSketch
        LireRepere Esq.ModelToSketchTransform
        For k = 0 To 2
            If Abs(RepM(k, 2)) > 0.9 Then Set PlanBase(k) = p(i)
        Next
        FermerVide Doc.SketchManager
    Next
End Sub

' Une esquisse vide disparait en se fermant ; si SolidWorks la garde, on la supprime.
Private Sub FermerVide(ByVal gestion As Object)
    Dim f As Object
    Doc.ClearSelection2 True
    gestion.InsertSketch True
    Set f = Doc.FeatureByPositionReverse(0)
    If f.GetTypeName2() = "ProfileFeature" Then
        If Not IsArray(f.GetSpecificFeature2().GetSketchSegments()) Then Supprimer f
    End If
End Sub

Private Sub Bilan(ByVal v As Double, ByVal x As Double, ByVal y As Double, ByVal z As Double, ByVal a As Double)
    BV = v: BX = x: BYY = y: BZ = z: BA = a
    NbTest = 0
End Sub

' Un point sur chaque face de l'original : x y z, x y z...
Private Sub Points(ByVal liste As String)
    Dim t As Variant, c As Variant, i As Long
    t = Split(Trim(liste), ",")
    For i = 0 To UBound(t)
        c = Split(Trim(t(i)), " ")
        TestX(NbTest) = Val(c(0)): TestY(NbTest) = Val(c(1)): TestZ(NbTest) = Val(c(2))
        NbTest = NbTest + 1
    Next
End Sub

' attendues : le nombre de fonctions que la piece doit avoir.
Private Sub Fin(ByVal attendues As Long)
    Dim chemin As String, e As Long, w As Long, dist As Double, eqOk As String, msg As String, ok As Boolean
    EsqNom = "controle final"
    On Error Resume Next
    Doc.ClearSelection2 True
    Reconstruire Doc
    dist = -1
    dist = EcartPoints(Doc)
    Signaler "controle des points"
    ok = Conforme(dist) And NbFon = attendues
    Signaler "controle du volume"
    Habiller TitrePiece, QuantitePiece
    eqOk = ""
    If ok And ModeEquations And NbEq > 0 Then eqOk = PoserEquations(dist)
    Signaler "equations"
    Mesurer Doc
    Signaler "mesures"
    msg = NumeroPiece & " " & NomPiece & " : volume " & N3(MV) & " mm3 (original " & N3(BV) & "), surface " & N3(MA) & " mm2 (" & N3(BA) & "), " & IIf(dist < 0, "points non mesures", "ecart maxi sur " & NbTest & " faces " & N5(dist) & " mm")
    msg = msg & " ; " & NbFon & " fonctions, " & NbCotesOk & " cotes, " & NbEsqFixes & " esquisses totalement contraintes sur " & NbEsq & eqOk
    If NbCotesKo + NbRelKo > 0 Then msg = msg & " ; " & NbCotesKo & " cotes et " & NbRelKo & " relations non posees"
    If NbEcarts > 0 Then msg = msg & " ; " & NbEcarts & " fonction(s) a revoir"
    If Signaler("phrase du rapport") Then msg = NumeroPiece & " " & NomPiece & " : volume " & MV & " (original " & BV & ")"
    Reussie = ok
    Constat = msg
    Doc.ClearSelection2 True
    Doc.ShowNamedView2 "", 7
    Doc.ViewZoomtofit2
    chemin = Dossier & "\" & NomPiece & ".SLDPRT"
    If Dir(chemin) <> "" Then
        If chemin = Ecrite Then                                   ' le premier essai n'est pas garde
            Kill chemin
        Else
            MettreDeCote chemin
        End If
    End If
    Err.Clear
    If Not Doc.Extension.SaveAs(chemin, 0, 1, Nothing, e, w) Then Doc.SaveAs3 chemin, 0, 1
    Ecrite = IIf(Dir(chemin) <> "", chemin, "")
    If Ecrite = "" Then
        NbNonEcrites = NbNonEcrites + 1
        Alerter "fichier non enregistre (erreur " & e & ") : est-il ouvert ailleurs ?"
    End If
    If EXPORTER_STEP Then
        If Dir(Dossier & "\STEP", 16) = "" Then MkDir Dossier & "\STEP"
        Doc.Extension.SaveAs Dossier & "\STEP\" & NomPiece & ".STEP", 0, 1, Nothing, e, w
    End If
    Journal IIf(ok, "OK      ", "ECART   ") & msg & Alertes
    If Not Examen Then Examiner Doc
    If Not GARDER_OUVERTES Then swApp.CloseDoc Doc.GetTitle()
    Set Doc = Nothing
End Sub

Private Sub Reconstruire(ByVal piece As Object)
    On Error Resume Next
    piece.ForceRebuild3 False
    If Signaler("ForceRebuild3") Then piece.EditRebuild3
End Sub

' Une fois par lancement : ce que repondent les commandes du controle final. Cela permet de corriger la macro a distance.
Private Sub Examiner(ByVal piece As Object)
    Dim corps As Variant, faces As Variant, v As Variant, s As Object, x As Double, y As Double, z As Double, a As Double, n1 As Long, n2 As Long, n3 As Long
    On Error Resume Next
    Examen = True
    x = TestX(0) / 1000: y = TestY(0) / 1000: z = TestZ(0) / 1000
    v = swApp.GetCurrentLanguage()
    Dire "langue", v
    Dire "reperes des esquisses", TexteReperes
    v = piece.ForceRebuild3(False)
    Dire "reconstruction", v
    corps = piece.GetBodies2(0, False)
    v = UBound(corps) + 1
    Dire "corps", v
    faces = corps(0).GetFaces()
    v = UBound(faces) + 1
    Dire "faces", v
    v = faces(0).GetBox()
    Dire "boite de la face 0", v
    v = Empty
    v = faces(0).GetClosestPointOn(x, y, z)
    Dire "point le plus proche sur la face 0", v
    v = Empty
    v = faces(0).GetClosestPointOn(0.001, 0.002, 0.003)
    Dire "le meme, avec des nombres", v
    Set s = faces(0).GetSurface()
    v = s.Identity()
    Dire "genre de surface", v
    v = Empty
    v = s.GetClosestPointOn(x, y, z)
    Dire "point le plus proche sur la surface 0", v
    v = faces(0).GetClosestPointOn(x, y, z)
    n1 = Err.Number: Err.Clear
    a = 3 ^ 2
    n2 = Err.Number: Err.Clear
    v = faces(0).GetClosestPointOn(x, y, z)
    Err.Clear
    a = Sqr(9)
    n3 = Err.Number: Err.Clear
    v = n1 & " " & n2 & " " & n3
    Dire "erreurs : distance, puissance, racine", v
End Sub

Private Sub Dire(ByVal nom As String, ByVal v As Variant)
    Dim i As Long, t As String
    If Err.Number <> 0 Then
        t = "erreur " & Err.Number & ", " & Err.Description
        Err.Clear
    ElseIf IsArray(v) Then
        For i = 0 To UBound(v)
            If i < 6 Then t = t & " " & Format(v(i), "0.000000000")
        Next
    Else
        t = CStr(v)
    End If
    Journal "        examen, " & nom & " : " & t
End Sub

' Une piece deja enregistree n'est jamais ecrasee, tu l'as peut-etre modifiee : elle part dans "Anciennes versions", avec un numero.
Private Sub MettreDeCote(ByVal chemin As String)
    Dim ancien As String, n As Long
    On Error Resume Next
    ancien = Dossier & "\Anciennes versions"
    If Dir(ancien, 16) = "" Then MkDir ancien
    For n = 1 To 9999
        If Dir(ancien & "\" & NomPiece & " " & n & ".SLDPRT") = "" Then Exit For
    Next
    Name chemin As ancien & "\" & NomPiece & " " & n & ".SLDPRT"
End Sub

' La piece finie est-elle l'original ? Volume, centre de gravite, surface, et un point sur chaque face.
Private Function Conforme(ByVal dist As Double) As Boolean
    Dim tol As Double
    Mesurer Doc
    If MV <= 0 Then Exit Function
    tol = 0.05 + 0.0001 * BV
    Conforme = Abs(MV - BV) < tol And Abs(MA - BA) < 0.1 + 0.0002 * BA And dist < 0.01
    If Abs(MX / MV - BX) + Abs(MY / MV - BYY) + Abs(MZ / MV - BZ) > 0.01 Then Conforme = False
End Function

Private Sub Habiller(ByVal titre As String, ByVal quantite As Long)
    On Error Resume Next
    Doc.Extension.CustomPropertyManager("").Add3 "Designation", 30, titre, 1
    Doc.Extension.CustomPropertyManager("").Add3 "Matiere", 30, "PETG", 1
    Doc.Extension.CustomPropertyManager("").Add3 "Quantite", 30, CStr(quantite), 1
End Sub

' ===========================================================================================
'  ESQUISSES
' ===========================================================================================
Private Sub Esquisse(ByVal nom As String, ByVal axe As String)
    OuvrirEsquisse nom, Rang(axe), 0, PlanBase(Rang(axe))
End Sub

' Esquisse sur un plan parallele a un plan de base, a la cote h le long de l'axe.
Private Sub EsquisseDecalee(ByVal nom As String, ByVal axe As String, ByVal h As Double)
    Dim essai As Long, p As Object, inverse As Boolean
    If Abs(h) < 0.000001 Then
        OuvrirEsquisse nom, Rang(axe), 0, PlanBase(Rang(axe))     ' pas de plan decale de zero
        Exit Sub
    End If
    For essai = 0 To 1
        inverse = ((h < 0) Xor (essai = 1))
        Doc.ClearSelection2 True
        PlanBase(Rang(axe)).Select2 False, 0
        Geste = "InsertRefPlane"
        Doc.FeatureManager.InsertRefPlane IIf(inverse, 264, 8), Abs(h) / 1000, 0, 0, 0, 0
        Set p = Doc.FeatureByPositionReverse(0)
        p.Name = "Plan " & nom
        OuvrirEsquisse nom, Rang(axe), h, p
        If Abs(RepO(2) + RepM(Rang(axe), 2) * h / 1000) < 0.0000001 Then Exit Sub
        FermerVide Doc.SketchManager
        Supprimer p
    Next
    Err.Raise 1003, , "plan decale introuvable : " & nom
End Sub

Private Sub OuvrirEsquisse(ByVal nom As String, ByVal axe As Long, ByVal h As Double, ByVal plan As Object)
    EsqNom = nom: EsqAxe = axe: EsqH = h
    IU = IIf(axe = 0, 1, 0)
    IV = IIf(axe = 2, 1, 2)
    NbSeg = 0: NbCotesU = 0: NbCotesV = 0: RelRatees = 0: RelNoms = ""
    Geste = "InsertSketch"
    BordU0 = 1E+30: BordU1 = -1E+30: BordV0 = 1E+30: BordV1 = -1E+30
    EsqFermee = False: EsqSoudee = False
    Doc.ClearSelection2 True
    plan.Select2 False, 0
    Doc.SketchManager.InsertSketch True
    Set Esq = Doc.SketchManager.ActiveSketch
    If Esq Is Nothing Then Err.Raise 1004, , "l'esquisse " & nom & " ne s'ouvre pas"
    LireRepere Esq.ModelToSketchTransform
End Sub

Private Function Rang(ByVal axe As String) As Long
    Rang = InStr("XYZ", axe) - 1
End Function

' Passage des coordonnees du modele a celles de l'esquisse. On le lit de deux facons : dans la matrice de SolidWorks, et en lui faisant deplacer l'origine et
' un point de chaque axe. Un tableau doit lui etre envoye entre doubles parentheses : sans elles, il lit des zeros.
Private Sub LireRepere(ByVal tr As Object)
    Dim q As Object, a As Variant, v As Variant, p(2) As Double, o2(2) As Double, m2(2, 2) As Double
    Dim i As Long, j As Long, s1 As Double, s2 As Double, dif As Double
    Geste = "repere de l'esquisse"
    On Error Resume Next
    a = tr.ArrayData                                              ' lignes : les images des axes X, Y et Z, puis celle de l'origine
    Signaler "ArrayData"
    For j = 0 To 2
        RepO(j) = a(9 + j)
        For i = 0 To 2
            RepM(i, j) = a(3 * i + j)
            s1 = s1 + RepM(i, j) * RepM(i, j)
        Next
    Next
    If Not IsArray(a) Then s1 = 0
    Err.Clear
    For i = 0 To 3
        For j = 0 To 2
            p(j) = 0
        Next
        If i > 0 Then p(i - 1) = 1
        v = p
        Set q = Nothing
        Set q = Maths.CreatePoint((v))
        Set q = q.MultiplyTransform(tr)
        v = q.ArrayData
        For j = 0 To 2
            If i = 0 Then
                o2(j) = v(j)
            Else
                m2(i - 1, j) = v(j) - o2(j)
                s2 = s2 + m2(i - 1, j) * m2(i - 1, j)
            End If
        Next
    Next
    Err.Clear
    For j = 0 To 2
        dif = dif + Abs(RepO(j) - o2(j))
        For i = 0 To 2
            dif = dif + Abs(RepM(i, j) - m2(i, j))
        Next
    Next
    If Len(TexteReperes) < 600 Then
        TexteReperes = TexteReperes & " ["
        For i = 0 To 2
            TexteReperes = TexteReperes & " " & Round(RepM(i, 0)) & "," & Round(RepM(i, 1)) & "," & Round(RepM(i, 2))
        Next
        TexteReperes = TexteReperes & " ; " & N3(s1) & " " & N3(s2) & " " & N3(dif) & "]"
    End If
    On Error GoTo 0
    If Abs(s2 - 3) < 0.000001 And dif > 0.000001 Then             ' ils different : on croit les points
        For j = 0 To 2
            RepO(j) = o2(j)
            For i = 0 To 2
                RepM(i, j) = m2(i, j)
            Next
        Next
    ElseIf Abs(s1 - 3) > 0.000001 Then
        Err.Raise 1007, , "repere de l'esquisse illisible"
    End If
End Sub

Private Function EX(ByVal u As Double, ByVal v As Double) As Double
    EX = RepO(0) + (RepM(IU, 0) * u + RepM(IV, 0) * v + RepM(EsqAxe, 0) * EsqH) / 1000
End Function

Private Function EY(ByVal u As Double, ByVal v As Double) As Double
    EY = RepO(1) + (RepM(IU, 1) * u + RepM(IV, 1) * v + RepM(EsqAxe, 1) * EsqH) / 1000
End Function

' Cet axe du modele est-il horizontal dans l'esquisse ?
Private Function Horizontal(ByVal axe As Long) As Boolean
    Horizontal = (Abs(RepM(axe, 0)) > 0.5)
End Function

' Contours : "M u v" aller a ; "L u v" ligne jusqu'a ; "A cu cv u v s" arc de centre (cu, cv) jusqu'a (u, v) ; "C u v d" cercle.
Private Sub Contour(ByVal chemin As String)
    Dim t As Variant, i As Long, u As Double, v As Double
    t = Split(Trim(chemin), " ")
    Geste = "traits de l'esquisse"
    Doc.SketchManager.AddToDB = True                              ' pas d'accrochage : les coordonnees sont exactes
    Doc.SketchManager.DisplayWhenAdded = False
    i = 0
    Do While i <= UBound(t)
        Select Case t(i)
            Case "M"
                u = Val(t(i + 1)): v = Val(t(i + 2))
                i = i + 3
            Case "L"
                Trait u, v, Val(t(i + 1)), Val(t(i + 2))
                u = Val(t(i + 1)): v = Val(t(i + 2))
                i = i + 3
            Case "A"
                ArcDe Val(t(i + 1)), Val(t(i + 2)), u, v, Val(t(i + 3)), Val(t(i + 4)), Val(t(i + 5))
                u = Val(t(i + 3)): v = Val(t(i + 4))
                i = i + 6
            Case "C"
                Rond Val(t(i + 1)), Val(t(i + 2)), Val(t(i + 3)) / 2
                i = i + 4
            Case Else
                Err.Raise 1005, , "contour illisible : " & t(i)
        End Select
    Loop
    Doc.SketchManager.DisplayWhenAdded = True
    Doc.SketchManager.AddToDB = False
End Sub

Private Sub Trait(ByVal u1 As Double, ByVal v1 As Double, ByVal u2 As Double, ByVal v2 As Double)
    Dim s As Object, k As Long
    For k = 0 To 1
        If k = 1 Then Doc.SketchManager.AddToDB = False           ' refuse : on le demande comme a la main
        Set s = Doc.SketchManager.CreateLine(EX(u1, v1), EY(u1, v1), 0, EX(u2, v2), EY(u2, v2), 0)
        If Not s Is Nothing Then Exit For
    Next
    Doc.SketchManager.AddToDB = True
    Retenir s, "L", u1, v1, u2, v2, 0, 0, 0
End Sub

Private Sub ArcDe(ByVal cu As Double, ByVal cv As Double, ByVal u1 As Double, ByVal v1 As Double, ByVal u2 As Double, ByVal v2 As Double, ByVal sens As Double)
    Dim s As Object, d As Long, k As Long
    d = sens
    If RepM(IU, 0) * RepM(IV, 1) - RepM(IV, 0) * RepM(IU, 1) < 0 Then d = -d      ' plan vu de l'autre cote
    For k = 0 To 1
        If k = 1 Then Doc.SketchManager.AddToDB = False
        Set s = Doc.SketchManager.CreateArc(EX(cu, cv), EY(cu, cv), 0, EX(u1, v1), EY(u1, v1), 0, EX(u2, v2), EY(u2, v2), 0, d)
        If Not s Is Nothing Then Exit For
    Next
    Doc.SketchManager.AddToDB = True
    Retenir s, "A", u1, v1, u2, v2, cu, cv, RacineCarree((u1 - cu) * (u1 - cu) + (v1 - cv) * (v1 - cv))
End Sub

Private Sub Rond(ByVal cu As Double, ByVal cv As Double, ByVal r As Double)
    Dim s As Object
    Set s = Doc.SketchManager.CreateCircleByRadius(EX(cu, cv), EY(cu, cv), 0, r / 1000)
    Retenir s, "C", cu - r, cv - r, cu + r, cv + r, cu, cv, r
End Sub

Private Sub Retenir(ByVal s As Object, ByVal genre As String, ByVal u1 As Double, ByVal v1 As Double, ByVal u2 As Double, ByVal v2 As Double, ByVal cu As Double, ByVal cv As Double, ByVal r As Double)
    If s Is Nothing Then
        Err.Raise 1006, , "un trait de l'esquisse " & EsqNom & " est refuse : " & genre & NbSeg & " de (" & N3(EX(u1, v1) * 1000) & ", " & N3(EY(u1, v1) * 1000) & ") a (" & N3(EX(u2, v2) * 1000) & ", " & N3(EY(u2, v2) * 1000) & ")"
    End If
    Set SegObj(NbSeg) = s
    SegGenre(NbSeg) = genre
    SegU1(NbSeg) = u1: SegV1(NbSeg) = v1: SegU2(NbSeg) = u2: SegV2(NbSeg) = v2
    SegCU(NbSeg) = cu: SegCV(NbSeg) = cv: SegR(NbSeg) = r
    NbSeg = NbSeg + 1
    If u1 < BordU0 Then BordU0 = u1
    If u2 < BordU0 Then BordU0 = u2
    If u1 > BordU1 Then BordU1 = u1
    If u2 > BordU1 Then BordU1 = u2
    If v1 < BordV0 Then BordV0 = v1
    If v2 < BordV0 Then BordV0 = v2
    If v1 > BordV1 Then BordV1 = v1
    If v2 > BordV1 Then BordV1 = v2
End Sub

' Trait d'axe d'une revolution, le long de u ou de v, a cote du profil pour ne rien toucher.
Private Sub AxeDeRevolution(ByVal sensAxe As String)
    Dim s As Object, a As Double, b As Double
    If sensAxe = "u" Then a = BordU0 - 12 Else a = BordV0 - 12
    b = a + 8
    Doc.SketchManager.AddToDB = True
    If sensAxe = "u" Then
        Set s = Doc.SketchManager.CreateCenterLine(EX(a, 0), EY(a, 0), 0, EX(b, 0), EY(b, 0), 0)
    Else
        Set s = Doc.SketchManager.CreateCenterLine(EX(0, a), EY(0, a), 0, EX(0, b), EY(0, b), 0)
    End If
    Doc.SketchManager.AddToDB = False
    If s Is Nothing Then Err.Raise 1006, , "axe de revolution refuse : " & EsqNom
    Set SegAxe = s
    Souder Esq
    On Error Resume Next
    Doc.ClearSelection2 True
    If sensAxe = "u" Then
        PtObj(PointEn(a, 0)).Select4 False, Nothing
        PtObj(PointEn(b, 0)).Select4 True, Nothing
    Else
        PtObj(PointEn(0, a)).Select4 False, Nothing
        PtObj(PointEn(0, b)).Select4 True, Nothing
    End If
    Doc.SketchAddConstraints "sgFIXED"
    Doc.ClearSelection2 True
End Sub

Private Sub LirePoints(ByVal s As Object)
    Dim v As Variant, i As Long
    NbPts = 0
    Geste = "GetSketchPoints2"
    v = s.GetSketchPoints2()
    If Not IsArray(v) Then Exit Sub
    NbPts = UBound(v) + 1
    ReDim PtObj(NbPts)
    ReDim PtX(NbPts)
    ReDim PtY(NbPts)
    For i = 0 To NbPts - 1
        Set PtObj(i) = v(i)
        PtX(i) = PtObj(i).X
        PtY(i) = PtObj(i).Y
    Next
End Sub

' Les traits qui se suivent partagent-ils bien leurs bouts ? Sinon on fusionne les points confondus.
Private Sub Souder(ByVal s As Object)
    Dim i As Long, j As Long, fini As Boolean
    LirePoints s
    Do
        fini = True
        For i = 0 To NbPts - 2
            For j = i + 1 To NbPts - 1
                If Abs(PtX(i) - PtX(j)) < 0.00000001 And Abs(PtY(i) - PtY(j)) < 0.00000001 Then
                    If Fusionner(i, j) Then
                        fini = False
                    Else
                        Alerter "points non fusionnes dans " & EsqNom
                    End If
                    Exit For
                End If
            Next
            If j < NbPts Or Not fini Then Exit For
        Next
    Loop Until fini
    EsqSoudee = True
End Sub

' Deux points confondus deviennent un seul. Trois facons de le demander ; on recompte les points pour savoir si c'est fait.
Private Function Fusionner(ByVal i As Long, ByVal j As Long) As Boolean
    Dim k As Long, avant As Long, deux(1) As Object, v As Variant, r As Object
    On Error Resume Next
    avant = NbPts
    For k = 0 To 2
        Doc.ClearSelection2 True
        PtObj(i).Select4 False, Nothing
        PtObj(j).Select4 True, Nothing
        If k = 0 Then
            Set deux(0) = PtObj(i)
            Set deux(1) = PtObj(j)
            v = deux
            Set r = Esq.RelationManager.AddRelation((v), 42)
        Else
            Doc.SketchAddConstraints IIf(k = 1, "sgMERGEPOINTS", "sgCOINCIDENT")
        End If
        LirePoints Esq
        If NbPts < avant Then
            Fusionner = True
            Exit Function
        End If
    Next
End Function

Private Function PointEn(ByVal u As Double, ByVal v As Double) As Long
    Dim i As Long, x As Double, y As Double, d As Double, mieux As Double
    x = EX(u, v): y = EY(u, v)
    mieux = 0.0000001
    PointEn = -1
    For i = 0 To NbPts - 1
        d = Abs(PtX(i) - x) + Abs(PtY(i) - y)
        If d < mieux Then
            mieux = d
            PointEn = i
        End If
    Next
End Function

' Un repere designe un point ou un trait : "O" l'origine ; "3s", "3e", "3c" : debut, fin ou centre du trait 3 ; "3" : le trait.
Private Function Repere(ByVal rep As String) As Object
    Dim n As Long, k As Long
    Set Repere = Nothing
    If rep = "O" Then
        Set Repere = Origine
        Exit Function
    End If
    n = Val(rep)
    k = -1
    Select Case Right(rep, 1)
        Case "s": k = PointEn(SegU1(n), SegV1(n))
        Case "e": k = PointEn(SegU2(n), SegV2(n))
        Case "c": k = PointEn(SegCU(n), SegCV(n))
        Case Else: Set Repere = SegObj(n)
    End Select
    If k >= 0 Then Set Repere = PtObj(k)
End Function

' Selectionne un repere. L'origine peut se designer de trois facons ; MemoOrigine retient celle qui marche.
Private Function Choisir(ByVal rep As String, ByVal ajoute As Boolean) As Boolean
    Dim o As Object
    If rep = "O" And MemoOrigine > 0 Then
        Choisir = Doc.Extension.SelectByID2(IIf(MemoOrigine = 1, "Point1@" & NomOrigine, ""), "EXTSKETCHPOINT", 0, 0, 0, ajoute, 0, Nothing, 0)
        Exit Function
    End If
    Set o = Repere(rep)
    If Not o Is Nothing Then Choisir = o.Select4(ajoute, Nothing)
End Function

Private Function ChoisirDeux(ByVal a As String, ByVal b As String) As Boolean
    Doc.ClearSelection2 True
    If Not Choisir(a, False) Then Exit Function
    If b <> "" Then
        If Not Choisir(b, True) Then Exit Function
    End If
    ChoisirDeux = True
End Function

' Relations : H horizontal (le long de u), V vertical (le long de v), T tangents, E rayons egaux, O sur l'origine, HO / VO aligne avec l'origine,
' HP / VP deux points alignes. Les numeros sont ceux de swConstraintType_e.
Private Sub Relations(ByVal liste As String)
    Dim t As Variant, g As Variant, r As Variant, i As Long, n As Long, genre As Long, autre As String, droit As Boolean, ok As Boolean
    If Not EsqSoudee Then Souder Esq
    If Not ModeCotes Then Exit Sub
    droit = Horizontal(IU)
    t = Split(Trim(liste), " ")
    For i = 0 To UBound(t)
        g = Split(t(i), ":")
        r = Split(g(1), ",")
        autre = ""
        If UBound(r) > 0 Then autre = r(1)
        If g(0) = "O" Or g(0) = "HO" Or g(0) = "VO" Then autre = "O"
        Select Case g(0)
            Case "H": genre = IIf(droit, 4, 5)
            Case "V": genre = IIf(droit, 5, 4)
            Case "T": genre = 6
            Case "O": genre = 9
            Case "E": genre = 14
            Case "HO", "HP": genre = IIf(droit, 25, 26)
            Case "VO", "VP": genre = IIf(droit, 26, 25)
        End Select
        ok = Relier(genre, r(0), autre)
        If Not ok And g(0) = "E" Then                             ' rayons egaux refuses : le deuxieme aura sa propre cote
            n = Val(autre)
            If SegGenre(n) = "C" Then
                ok = Coter("Diametre_" & n, "D", autre, "", 2 * SegR(n))
            Else
                ok = Coter("Rayon_" & n, "R", autre, "", SegR(n))
            End If
        End If
        If Not ok Then
            RelRatees = RelRatees + 1
            RelNoms = RelNoms & " " & t(i)
        End If
    Next
    Doc.ClearSelection2 True
End Sub

' Pose une relation sur un ou deux reperes. SolidWorks ne dit rien quand il la refuse : on verifie que l'esquisse en compte une de plus. Sinon on essaie
' les autres noms de la relation, puis l'autre commande, puis une autre facon de designer l'origine.
Private Function Relier(ByVal genre As Long, ByVal a As String, ByVal b As String) As Boolean
    Dim noms As Variant, v As Variant, k As Long, tour As Long, n As Long, un(0) As Object, deux(1) As Object, r As Object
    On Error Resume Next
    Select Case genre
        Case 4: noms = Array("sgHORIZONTAL2D", "sgHORIZONTAL")
        Case 5: noms = Array("sgVERTICAL2D", "sgVERTICAL")
        Case 6: noms = Array("sgTANGENT")
        Case 9: noms = Array("sgCOINCIDENT")
        Case 14: noms = Array("sgSAMELENGTH")
        Case 17: noms = Array("sgFIXED")
        Case 25: noms = Array("sgHORIZONTALPOINTS2D", "sgHORIZPOINTS2D", "sgHORIZPOINTS")
        Case 26: noms = Array("sgVERTPOINTS2D", "sgVERTICALPOINTS2D", "sgVERTPOINTS")
    End Select
    For tour = 0 To IIf(b = "O", 2, 0)
        For k = 0 To UBound(noms) + 1
            n = NbRelations(Esq)
            If ChoisirDeux(a, b) Then
                If k <= UBound(noms) Then
                    Doc.SketchAddConstraints noms(k)
                ElseIf b = "" Then
                    Set un(0) = Repere(a)
                    v = un
                    Set r = Esq.RelationManager.AddRelation((v), genre)
                Else
                    Set deux(0) = Repere(a)
                    Set deux(1) = Repere(b)
                    v = deux
                    Set r = Esq.RelationManager.AddRelation((v), genre)
                End If
                If NbRelations(Esq) > n Then
                    Relier = True
                    Exit Function
                End If
            End If
        Next
        If b = "O" Then MemoOrigine = (MemoOrigine + 1) Mod 3
    Next
End Function

Private Function NbRelations(ByVal s As Object) As Long
    On Error Resume Next
    NbRelations = s.RelationManager.GetRelationsCount(0)
End Function

' Cotes : "nom|genre|repere|repere|valeur;..." ; genre : U ou V distance le long de u ou de v, D diametre, R rayon.
Private Sub Cotes(ByVal liste As String)
    Dim t As Variant, c As Variant, i As Long
    If Not EsqSoudee Then Souder Esq
    If Not ModeCotes Then Exit Sub
    t = Split(liste, ";")
    For i = 0 To UBound(t)
        c = Split(t(i), "|")
        If Coter(c(0), c(1), c(2), c(3), Val(c(4))) Then
            NbCotesOk = NbCotesOk + 1
        Else
            NbCotesKo = NbCotesKo + 1
            If NbCotesKo <= 8 Then Alerter "cote non posee : " & c(0) & " de l'esquisse " & EsqNom & " (" & t(i) & ") : " & Essais
        End If
    Next
    Doc.ClearSelection2 True
End Sub

Private Function Coter(ByVal nom As String, ByVal genre As String, ByVal a As String, ByVal b As String, ByVal valeur As Double) As Boolean
    Dim dd As Object, d As Object, n As Long, tour As Long, pas As Double, u As Double, v As Double, surOrigine As Boolean
    On Error GoTo Rate
    Essais = "SolidWorks n'a rien rendu"
    pas = 4 + (BordU1 - BordU0 + BordV1 - BordV0) / 30
    If genre = "D" Or genre = "R" Then
        n = Val(a)
        Doc.ClearSelection2 True
        SegObj(n).Select4 False, Nothing
        u = SegCU(n) + SegR(n) * 0.9 + pas / 3: v = SegCV(n) + SegR(n) * 0.9 + pas / 3
        Set dd = Doc.AddDimension2(MO(0, u, v), MO(1, u, v), MO(2, u, v))
    Else
        If genre = "U" Then
            NbCotesU = NbCotesU + 1
            u = (MilieuU(a) + MilieuU(b)) / 2: v = BordV0 - NbCotesU * pas
        Else
            NbCotesV = NbCotesV + 1
            u = BordU0 - NbCotesV * pas: v = (MilieuV(a) + MilieuV(b)) / 2
        End If
        surOrigine = (a = "O" Or b = "O")
        For tour = 0 To IIf(surOrigine, 2, 0)
            If ChoisirDeux(a, b) Then
                If (genre = "U") = Horizontal(IU) Then
                    Set dd = Doc.AddHorizontalDimension2(MO(0, u, v), MO(1, u, v), MO(2, u, v))
                Else
                    Set dd = Doc.AddVerticalDimension2(MO(0, u, v), MO(1, u, v), MO(2, u, v))
                End If
            End If
            If Not dd Is Nothing Then Exit For
            If surOrigine Then MemoOrigine = (MemoOrigine + 1) Mod 3
        Next
    End If
    If dd Is Nothing Then Exit Function
    Set d = dd.GetDimension2(0)
    d.Name = nom
    v = Abs(d.SystemValue) * 1000
    Essais = "elle vaut " & N5(v)
    Coter = (Abs(v - valeur) < 0.00001)
    Exit Function
Rate:
    Essais = "erreur " & Err.Number & ", " & Err.Description
    Coter = False
End Function

' Coordonnees du modele (en metres) d'un point du plan de l'esquisse.
Private Function MO(ByVal k As Long, ByVal u As Double, ByVal v As Double) As Double
    If k = IU Then
        MO = u / 1000
    ElseIf k = IV Then
        MO = v / 1000
    Else
        MO = EsqH / 1000
    End If
End Function

Private Function MilieuU(ByVal rep As String) As Double
    Dim n As Long
    If rep = "O" Then Exit Function
    n = Val(rep)
    Select Case Right(rep, 1)
        Case "s": MilieuU = SegU1(n)
        Case "e": MilieuU = SegU2(n)
        Case "c": MilieuU = SegCU(n)
    End Select
End Function

Private Function MilieuV(ByVal rep As String) As Double
    Dim n As Long
    If rep = "O" Then Exit Function
    n = Val(rep)
    Select Case Right(rep, 1)
        Case "s": MilieuV = SegV1(n)
        Case "e": MilieuV = SegV2(n)
        Case "c": MilieuV = SegCV(n)
    End Select
End Function

Private Sub Fermer(ByVal s As Object)
    Dim etat As Long
    If EsqFermee Then Exit Sub
    If Not EsqSoudee Then Souder s
    Doc.ClearSelection2 True
    Geste = "fermeture de l'esquisse"
    etat = s.GetConstrainedStatus()
    NbEsq = NbEsq + 1
    If etat = 3 Then
        NbEsqFixes = NbEsqFixes + 1
    Else
        NbRelKo = NbRelKo + RelRatees                             ' une relation refusee dans une esquisse totalement contrainte etait inutile
    End If
    If etat <> 3 And ModeCotes Then Alerter "esquisse " & EsqNom & " : etat " & etat & IIf(etat = 2, " (pas totalement contrainte)", "") & IIf(RelNoms = "", "", ", relations refusees" & Left(RelNoms, 120))
    Doc.SketchManager.InsertSketch True
    Set EsqFeat = Doc.FeatureByPositionReverse(0)
    EsqFeat.Name = "Esq " & EsqNom
    EsqFermee = True
End Sub

' ===========================================================================================
'  FONCTIONS
' ===========================================================================================
' Ce que la piece doit peser apres la prochaine fonction : volume et centre de gravite.
Private Sub Attendu(ByVal v As Double, ByVal x As Double, ByVal y As Double, ByVal z As Double)
    AV = v: AX = v * x: AY = v * y: AZ = v * z
    NbTest = 0
End Sub

' Extrusion qui ajoute ou enleve de la matiere, de la cote a a la cote b le long de l'axe normal a l'esquisse.
Private Sub Ajouter(ByVal a As Double, ByVal b As Double)
    Extruder False, a, b
End Sub

Private Sub Enlever(ByVal a As Double, ByVal b As Double)
    Extruder True, a, b
End Sub

' SolidWorks choisit un sens par defaut ; on prend le bon en comparant le resultat au volume et au centre de gravite attendus.
Private Sub Extruder(ByVal creuse As Boolean, ByVal a As Double, ByVal b As Double)
    Dim cas As Long, cle As Long, k As Long, nb As Long, combi As Long, e As Double, mieux As Double, choix As Long
    Fermer Esq
    If Abs(a + b) < 0.0000001 Then
        cas = 0: nb = 1                                           ' symetrique : plan milieu
    ElseIf a < 0 And b > 0 Then
        cas = 1: nb = 2                                           ' de part et d'autre du plan
    ElseIf a >= 0 Then
        cas = 2: nb = 4
    Else
        cas = 3: nb = 4
    End If
    cle = EsqAxe * 8 + IIf(creuse, 4, 0) + cas
    If Memo(cle) = 0 Then Memo(cle) = 1 + IIf(creuse, IIf(cas = 3, 2, 1), IIf(cas = 3, 3, 0))      ' premier essai : le plus probable
    choix = -1
    mieux = 1E+30
    Essais = ""
    For k = 0 To nb - 1
        combi = (Memo(cle) - 1 + k) Mod 4
        If nb = 2 Then combi = (Memo(cle) - 1 + k) Mod 2
        If nb = 1 Then combi = 0
        CreerExtrusion creuse, a, b, cas, combi
        If Nouvelle Is Nothing Then
            Essais = Essais & " " & combi & ":refus"
        Else
            e = Ecart(Doc)
            Essais = Essais & " " & combi & ":" & N3(e)
            If e <= TolFine(AV) Then
                Memo(cle) = combi + 1
                Garder EsqNom
                NommerCotes b - a, IIf(a >= 0, a, IIf(b <= 0, -b, 0)), IIf(cas = 1, -a, 0), IIf(cas = 1, b, 0)
                Exit Sub
            End If
            If e < mieux Then
                mieux = e
                choix = combi
            End If
            Supprimer Nouvelle
        End If
    Next
    If choix < 0 Then Err.Raise 1010, , "SolidWorks refuse la fonction " & EsqNom & " (essais" & Essais & ")"
    CreerExtrusion creuse, a, b, cas, choix
    If Nouvelle Is Nothing Then Err.Raise 1010, , "SolidWorks refuse la fonction " & EsqNom & " (essais" & Essais & ")"
    Juger Ecart(Doc), 0.05 + 0.00001 * AV
    Garder EsqNom
    NommerCotes b - a, IIf(a >= 0, a, IIf(b <= 0, -b, 0)), IIf(cas = 1, -a, 0), IIf(cas = 1, b, 0)
End Sub

Private Sub CreerExtrusion(ByVal creuse As Boolean, ByVal a As Double, ByVal b As Double, ByVal cas As Long, ByVal combi As Long)
    Dim un As Boolean, sensInv As Boolean, decInv As Boolean, fin1 As Long, depart As Long, L1 As Double, L2 As Double, dec As Double, deg As Double
    un = (cas <> 1)
    sensInv = ((combi And 1) = 1)
    decInv = ((combi And 2) = 2)
    fin1 = 0: depart = 0: dec = 0: deg = 0.0174532925199433
    L1 = (b - a) / 1000: L2 = L1
    Select Case cas
        Case 0: fin1 = 6
        Case 1: L1 = b / 1000: L2 = -a / 1000
        Case 2: dec = a / 1000
        Case 3: dec = -b / 1000
    End Select
    If dec > 0.0000000001 Then depart = 3
    Set Nouvelle = Nothing
    Doc.ClearSelection2 True
    EsqFeat.Select2 False, 0
    On Error Resume Next                                          ' une erreur vaut un refus
    If creuse Then
        Set Nouvelle = Doc.FeatureManager.FeatureCut3(un, False, sensInv, fin1, 0, L1, L2, False, False, False, False, deg, deg, False, False, False, False, False, True, True, True, True, False, depart, dec, decInv)
        Signaler "FeatureCut3"
    Else
        Set Nouvelle = Doc.FeatureManager.FeatureExtrusion3(un, False, sensInv, fin1, 0, L1, L2, False, False, False, False, deg, deg, False, False, False, False, True, True, True, depart, dec, decInv)
        Signaler "FeatureExtrusion3"
    End If
    Doc.SelectionManager.EnableContourSelection = False
    Doc.ClearSelection2 True
End Sub

' Revolution d'un tour complet autour du trait d'axe de l'esquisse.
Private Sub Tourner(ByVal creuse As Boolean)
    Dim essai As Long, choix As Object
    Fermer Esq
    Essais = ""
    For essai = 0 To 1
        Set Nouvelle = Nothing
        Doc.ClearSelection2 True
        EsqFeat.Select2 False, 0
        If essai = 1 Then                                         ' l'axe n'a pas ete reconnu tout seul : on le designe
            Set choix = Doc.SelectionManager.CreateSelectData()
            choix.Mark = 16
            SegAxe.Select4 True, choix
        End If
        On Error Resume Next
        Set Nouvelle = Doc.FeatureManager.FeatureRevolve2(True, True, False, creuse, False, False, 0, 0, 6.28318530717959, 0, False, False, 0.01, 0.01, 0, 0, 0, True, True, True)
        Signaler "FeatureRevolve2"
        On Error GoTo 0
        Doc.SelectionManager.EnableContourSelection = False
        Doc.ClearSelection2 True
        If Not Nouvelle Is Nothing Then Exit For
    Next
    If Nouvelle Is Nothing Then Err.Raise 1011, , "SolidWorks refuse la revolution " & EsqNom
    Juger Ecart(Doc), 0.05 + 0.00001 * AV
    Garder EsqNom
End Sub

' L'esquisse en cours (un cercle) devient le depart d'une helice, le long de +X.
Private Sub DepartHelice(ByVal hauteur As Double, ByVal pas As Double)
    Fermer Esq
    Set CercleFeat = EsqFeat
    HelH = hauteur: HelPas = pas
End Sub

' Balaye le profil en cours le long de l'helice. Le sens de l'helice et son angle de depart sont choisis en verifiant le resultat.
Private Sub Balayer(ByVal creuse As Boolean)
    Dim sens As Long, k As Long, combi As Long, h As Object, e As Double, tol As Double, mieux As Double, sensM As Long, combiM As Long
    Fermer Esq
    tol = 0.05 + 0.002 * Abs(AV - QV)
    mieux = 1E+30
    Essais = ""
    For sens = 0 To 1
        For k = 0 To 15
            combi = (MemoHelice + k) Mod 16
            Essais = Essais & " " & ((MemoSens + sens) Mod 2) & "/" & combi & ":"
            Set h = CreerHelice(combi)
            If h Is Nothing Then
                Essais = Essais & "pas d'helice"
            Else
                CreerBalayage h, creuse, IIf((MemoSens + sens) Mod 2 = 0, 0, 10)
                If Nouvelle Is Nothing Then
                    Essais = Essais & "refus"
                Else
                    e = Ecart(Doc)
                    Essais = Essais & N3(e)
                    If e <= tol Then
                        MemoHelice = combi
                        MemoSens = (MemoSens + sens) Mod 2
                        h.Name = "Helice " & EsqNom
                        Garder EsqNom
                        Exit Sub
                    End If
                    If e < mieux Then
                        mieux = e
                        combiM = combi
                        sensM = (MemoSens + sens) Mod 2
                    End If
                    Supprimer Nouvelle
                End If
                Supprimer h
            End If
        Next
    Next
    If mieux > 9E+29 Then Err.Raise 1012, , "SolidWorks refuse le balayage " & EsqNom & " (essais" & Essais & ")"
    Set h = CreerHelice(combiM)
    h.Name = "Helice " & EsqNom
    CreerBalayage h, creuse, IIf(sensM = 0, 0, 10)
    Juger Ecart(Doc), tol
    Garder EsqNom
End Sub

Private Function CreerHelice(ByVal combi As Long) As Object
    Dim f As Object, inverse As Boolean, horaire As Boolean
    inverse = ((combi And 2) = 2)
    horaire = ((combi And 1) = 1)
    Set CreerHelice = Nothing
    Doc.ClearSelection2 True
    CercleFeat.Select2 False, 0
    On Error Resume Next
    Doc.InsertHelix inverse, horaire, False, False, 2, HelH / 1000, HelPas / 1000, HelH / HelPas, 0, (combi \ 4) * 1.5707963267949
    Signaler "InsertHelix"
    On Error GoTo 0
    Doc.ClearSelection2 True
    Set f = Doc.FeatureByPositionReverse(0)
    If f.GetTypeName2() = "Helix" Then Set CreerHelice = f
End Function

Private Sub CreerBalayage(ByVal h As Object, ByVal creuse As Boolean, ByVal alignement As Long)
    Set Nouvelle = Nothing
    Doc.ClearSelection2 True
    EsqFeat.Select2 False, 1
    h.Select2 True, 4
    On Error Resume Next
    If creuse Then
        Set Nouvelle = Doc.FeatureManager.InsertCutSwept4(False, False, 0, False, False, 0, 0, False, 0, 0, 0, alignement, True, True, 0, True, True, True, False)
        Signaler "InsertCutSwept4"
    Else
        Set Nouvelle = Doc.FeatureManager.InsertProtrusionSwept3(False, False, 0, False, False, 0, 0, False, 0, 0, 0, alignement, True, True, True, 0, True)
        Signaler "InsertProtrusionSwept3"
    End If
    Doc.ClearSelection2 True
End Sub

' L'esquisse en cours devient la section k du prochain creux lisse. C'est un profil calcule (denture) : on le fixe, ses points n'ont pas de cote qui ait
' un sens.
Private Sub Section(ByVal k As Long)
    Dim i As Long
    If Not EsqSoudee Then Souder Esq
    If ModeCotes Then
        For i = 0 To NbSeg - 1
            If Not Relier(17, CStr(i), "") Then RelRatees = RelRatees + 1
        Next
    End If
    Fermer Esq
    SecNom(k) = "Esq " & EsqNom
    Set SecObj(k) = EsqFeat
    SecP(k, 0) = MO(0, SegU1(0), SegV1(0)): SecP(k, 1) = MO(1, SegU1(0), SegV1(0)): SecP(k, 2) = MO(2, SegU1(0), SegV1(0))
    NbSections = k
End Sub

' Enlevement lisse a travers les sections : un creux entre deux dents.
Private Sub Lisser(ByVal nom As String)
    Dim essai As Long, i As Long, e As Double, tol As Double, suite As Boolean
    EsqNom = nom
    tol = 0.05 + 0.002 * Abs(AV - QV)
    Essais = ""
    For essai = 0 To 1
        Set Nouvelle = Nothing
        Doc.ClearSelection2 True
        For i = 1 To NbSections
            suite = (i > 1)
            If essai = 0 Then                                     ' chaque section est saisie par le meme sommet : pas de vrille
                Doc.Extension.SelectByID2 SecNom(i), "SKETCH", SecP(i, 0), SecP(i, 1), SecP(i, 2), suite, 1, Nothing, 0
            Else
                SecObj(i).Select2 suite, 1
            End If
        Next
        On Error Resume Next
        Set Nouvelle = Doc.FeatureManager.InsertCutBlend(False, True, False, 1, 0, 0, False, 0, 0, 0, True, True)
        Signaler "InsertCutBlend"
        On Error GoTo 0
        Doc.ClearSelection2 True
        If Nouvelle Is Nothing Then
            Essais = Essais & " " & essai & ":refus"
        Else
            e = Ecart(Doc)
            Essais = Essais & " " & essai & ":" & N3(e)
            If e <= tol Or essai = 1 Then Exit For
            Supprimer Nouvelle
        End If
    Next
    NbSections = 0
    If Nouvelle Is Nothing Then Err.Raise 1013, , "SolidWorks refuse le lissage " & nom & " (essais" & Essais & ")"
    Juger e, tol
    Garder EsqNom
End Sub

' Repetition circulaire de fonctions deja creees : noms separes par "|" ; n exemplaires en tout, angle en degres entre deux.
Private Sub Repeter(ByVal nom As String, ByVal axe As String, ByVal n As Long, ByVal angle As Double, ByVal noms As String)
    Dim t As Variant, k As Long, i As Long, j As Long, e As Double, tol As Double, sens As Boolean, geom As Boolean, suite As Boolean
    EsqNom = nom
    CreerAxe Rang(axe)
    t = Split(noms, "|")
    tol = 0.05 + 0.00001 * AV + 0.0005 * Abs(AV - QV)
    Essais = ""
    For k = 0 To 3
        sens = ((angle < 0) Xor ((k And 1) = 1))
        geom = (k >= 2)
        Set Nouvelle = Nothing
        Doc.ClearSelection2 True
        For i = 0 To UBound(t)
            For j = 0 To NbFon - 1
                If FonNom(j) = t(i) Then
                    suite = (i > 0)
                    FonObj(j).Select2 suite, 4
                End If
            Next
        Next
        AxeRef(Rang(axe)).Select2 True, 1
        On Error Resume Next
        Set Nouvelle = Doc.FeatureManager.FeatureCircularPattern4(n, Abs(angle) * 1.74532925199433E-02, sens, "NULL", geom, False, False)
        Signaler "FeatureCircularPattern4"
        On Error GoTo 0
        Doc.ClearSelection2 True
        If Nouvelle Is Nothing Then
            Essais = Essais & " " & k & ":refus"
        Else
            e = Ecart(Doc)
            Essais = Essais & " " & k & ":" & N3(e)
            If e <= tol Or k = 3 Then Exit For
            Supprimer Nouvelle
        End If
    Next
    If Nouvelle Is Nothing Then Err.Raise 1014, , "SolidWorks refuse la repetition " & nom & " (essais" & Essais & ")"
    Juger e, tol
    Garder EsqNom
End Sub

' Axe de reference, a l'intersection de deux plans de base.
Private Sub CreerAxe(ByVal k As Long)
    If Not AxeRef(k) Is Nothing Then Exit Sub
    Doc.ClearSelection2 True
    PlanBase((k + 1) Mod 3).Select2 False, 0
    PlanBase((k + 2) Mod 3).Select2 True, 0
    Geste = "InsertAxis2"
    Doc.InsertAxis2 True
    Doc.ClearSelection2 True
    Set AxeRef(k) = Doc.FeatureByPositionReverse(0)
    AxeRef(k).Name = "Axe " & Mid("XYZ", k + 1, 1)
End Sub

Private Sub Garder(ByVal nom As String)
    Geste = "nom de la fonction"
    Nouvelle.Name = nom
    FonNom(NbFon) = nom
    Set FonObj(NbFon) = Nouvelle
    NbFon = NbFon + 1
    PV = MV: PX = MX: PY = MY: PZ = MZ
    QV = AV: QX = AX: QY = AY: QZ = AZ
    NbTest = 0
End Sub

Private Sub Supprimer(ByVal f As Object)
    Doc.ClearSelection2 True
    f.Select2 False, 0
    Geste = "DeleteSelection2"
    Doc.Extension.DeleteSelection2 0                              ' la fonction seule : son esquisse reste
    Doc.ClearSelection2 True
End Sub

' Les cotes de l'extrusion (D1, D2...) recoivent un nom clair, d'apres leur valeur.
Private Sub NommerCotes(ByVal longueur As Double, ByVal depart As Double, ByVal dessous As Double, ByVal dessus As Double)
    Dim dd As Object, d As Object, v As Double, fait As String, nom As String
    On Error Resume Next
    fait = "|"
    Set dd = Nouvelle.GetFirstDisplayDimension()
    Do While Not dd Is Nothing
        Set d = dd.GetDimension2(0)
        nom = ""
        If Left(d.Name, 1) = "D" And Val(Mid(d.Name, 2)) > 0 Then
            v = Abs(d.SystemValue) * 1000
            If dessus > 0 And Abs(v - dessus) < 0.000001 And InStr(fait, "|Dessus|") = 0 Then
                nom = "Dessus"
            ElseIf dessous > 0 And Abs(v - dessous) < 0.000001 And InStr(fait, "|Dessous|") = 0 Then
                nom = "Dessous"
            ElseIf dessus = 0 And Abs(v - longueur) < 0.000001 And InStr(fait, "|Longueur|") = 0 Then
                nom = "Longueur"
            ElseIf depart > 0 And Abs(v - depart) < 0.000001 And InStr(fait, "|Depart|") = 0 Then
                nom = "Depart"
            End If
            If nom <> "" Then
                d.Name = nom
                fait = fait & nom & "|"
            End If
        End If
        Set dd = Nouvelle.GetNextDisplayDimension(dd)
    Loop
End Sub

' ===========================================================================================
'  MESURES
' ===========================================================================================
Private Sub Mesurer(ByVal piece As Object)
    Dim corps As Variant, m As Variant, i As Long, v As Double
    MV = 0: MX = 0: MY = 0: MZ = 0: MA = 0
    Geste = "GetMassProperties"
    corps = piece.GetBodies2(0, False)
    If Not IsArray(corps) Then Exit Sub
    For i = 0 To UBound(corps)
        m = corps(i).GetMassProperties(1)
        v = m(3) * 1000000000#
        MV = MV + v
        MX = MX + v * m(0) * 1000
        MY = MY + v * m(1) * 1000
        MZ = MZ + v * m(2) * 1000
        MA = MA + m(4) * 1000000#
    Next
End Sub

' Ce que la derniere fonction a change, moins ce qu'elle devait changer (mm3).
Private Function Ecart(ByVal piece As Object) As Double
    Dim d As Double
    Mesurer piece
    Ecart = Abs((MV - PV) - (AV - QV)) + (Abs((MX - PX) - (AX - QX)) + Abs((MY - PY) - (AY - QY)) + Abs((MZ - PZ) - (AZ - QZ))) / 100
    If NbTest > 0 Then
        d = EcartPoints(piece)
        If d > 0.02 Then Ecart = Ecart + 1000 * d
    End If
End Function

Private Function TolFine(ByVal v As Double) As Double
    TolFine = 0.01 + 0.000002 * v
End Function

Private Sub Juger(ByVal e As Double, ByVal tol As Double)
    If e <= tol Then Exit Sub
    NbEcarts = NbEcarts + 1
    Alerter "fonction a revoir : " & EsqNom & " (volume " & N3(MV) & ", attendu " & N3(AV) & ", essais" & Essais & ")"
End Sub

' Plus grande distance entre les points de controle et la surface de la piece (mm) ; -1 si SolidWorks ne veut pas la mesurer.
' Pour aller vite, on essaie d'abord les faces dont la boite contient le point ; les autres seulement si aucune ne convient.
Private Function EcartPoints(ByVal piece As Object) As Double
    Dim corps As Variant, faces As Variant, b As Variant, i As Long, j As Long, n As Long, tour As Long, dedans As Boolean
    Dim x As Double, y As Double, z As Double, d As Double, mieux As Double, pire As Double, f() As Object, bo() As Double
    Const M = 0.0002
    On Error Resume Next
    EcartPoints = -1
    corps = piece.GetBodies2(0, False)
    Signaler "GetBodies2"
    If Not IsArray(corps) Then Exit Function
    For i = 0 To UBound(corps)
        faces = Empty
        faces = corps(i).GetFaces()
        Signaler "GetFaces"
        If Not IsArray(faces) Then Exit Function
        ReDim Preserve f(n + UBound(faces))
        For j = 0 To UBound(faces)
            Set f(n) = faces(j)
            n = n + 1
        Next
    Next
    ReDim bo(n, 5)
    For i = 0 To n - 1
        b = Empty
        b = f(i).GetBox()
        Signaler "GetBox"
        If Not IsArray(b) Then b = Array(-9, -9, -9, 9, 9, 9)     ' boite inconnue : le point peut etre dedans
        For j = 0 To 2
            bo(i, j) = IIf(b(j) < b(j + 3), b(j), b(j + 3))
            bo(i, j + 3) = IIf(b(j) < b(j + 3), b(j + 3), b(j))
        Next
    Next
    For i = 0 To NbTest - 1
        x = TestX(i) / 1000: y = TestY(i) / 1000: z = TestZ(i) / 1000
        mieux = 1E+30
        For tour = 0 To 1
            For j = 0 To n - 1
                dedans = x > bo(j, 0) - M And y > bo(j, 1) - M And z > bo(j, 2) - M And x < bo(j, 3) + M And y < bo(j, 4) + M And z < bo(j, 5) + M
                If dedans = (tour = 0) Then
                    d = Distance(f(j), x, y, z)
                    If d >= 0 And d < mieux Then mieux = d
                    If mieux < 0.000001 Then Exit For
                End If
            Next
            If mieux < 0.0001 Then Exit For
        Next
        If mieux > 1E+29 Then Exit Function                       ' aucune face ne repond
        If mieux > pire Then pire = mieux
    Next
    Signaler "controle des points"
    EcartPoints = pire
End Function

' Distance d'un point a une face (mm) ; -1 si SolidWorks ne repond pas. On demande a la face, sinon a la surface qui la porte.
Private Function Distance(ByVal face As Object, ByVal x As Double, ByVal y As Double, ByVal z As Double) As Double
    Dim q As Variant, s As Object, dx As Double, dy As Double, dz As Double, essai As Long
    On Error Resume Next
    Distance = -1
    For essai = MemoDistance To 1
        q = Empty
        If essai = 0 Then
            q = face.GetClosestPointOn(x, y, z)
            Signaler "GetClosestPointOn, face"
        Else
            Set s = face.GetSurface()
            q = s.GetClosestPointOn(x, y, z)
            Signaler "GetClosestPointOn, surface"
        End If
        If IsArray(q) Then
            dx = (q(0) - x) * 1000: dy = (q(1) - y) * 1000: dz = (q(2) - z) * 1000
            Distance = RacineCarree(dx * dx + dy * dy + dz * dz)
            MemoDistance = essai
            Exit Function
        End If
    Next
End Function

' ===========================================================================================
'  VARIABLES GLOBALES ET EQUATIONS
' ===========================================================================================
' Les valeurs sont ecrites en fractions (2995 / 100) : la virgule ou le point decimal depend du PC, pas elles.
Private Sub Variable(ByVal nom As String, ByVal valeur As Double)
    Dim n As Double, d As Long
    d = 1
    n = valeur
    Do While Abs(n - Int(n + 0.5)) > 0.0000001 And d < 1000000
        d = d * 10
        n = valeur * d
    Loop
    Lier nom, Format(Int(n + 0.5), "0") & IIf(d > 1, " / " & d, "")
End Sub

Private Sub Lier(ByVal cote As String, ByVal expression As String)
    EqTexte(NbEq) = """" & cote & """ = " & expression
    NbEq = NbEq + 1
End Sub

Private Function PoserEquations(ByRef dist As Double) As String
    Dim g As Object, i As Long, k As Long, n As Long, avant As Long, d As Double
    On Error GoTo Rate
    Set g = Doc.GetEquationMgr()
    avant = g.GetCount()
    For i = 0 To NbEq - 1
        k = g.GetCount()
        g.Add2 -1, EqTexte(i), False
        If g.GetCount() = k Then Alerter "equation refusee : " & EqTexte(i)      ' on recompte : SolidWorks rend parfois -1 pour une equation acceptee
    Next
    n = g.GetCount() - avant
    g.EvaluateAll
    Reconstruire Doc
    d = EcartPoints(Doc)
    If Conforme(d) Then                                           ' celles qui sont acceptees restent, meme s'il en manque
        dist = d
        PoserEquations = ", " & n & " equations" & IIf(n < NbEq, " sur " & NbEq, "")
        Exit Function
    End If
    Alerter "avec les equations : volume " & N3(MV) & ", ecart des points " & N5(d)
    GoTo Retirer
Rate:
    Signaler "equations"
    Resume Retirer
Retirer:                                                          ' elles deforment la piece : on les enleve toutes, elle garde ses cotes
    On Error Resume Next
    For i = g.GetCount() - 1 To avant Step -1
        g.Delete i
    Next
    Reconstruire Doc
    dist = EcartPoints(Doc)
    PoserEquations = ", equations retirees (" & n & " acceptees sur " & NbEq & ")"
End Function

' ===========================================================================================
'  PETITS OUTILS
' ===========================================================================================
Private Sub Alerter(ByVal texte As String)
    NbAlertes = NbAlertes + 1
    If NbAlertes <= 30 Then Alertes = Alertes & Chr(13) & Chr(10) & "        " & texte
End Sub

' Retient une erreur de SolidWorks sans arreter la piece. Rend True s'il y en avait une. A appeler sous On Error Resume Next.
Private Function Signaler(ByVal quoi As String) As Boolean
    If Err.Number = 0 Then Exit Function
    Signaler = True
    NbErreurs = NbErreurs + 1
    If NbErreurs <= 6 Then Alerter quoi & " : erreur " & Err.Number & ", " & Err.Description & " (" & EsqNom & ")"
    Err.Clear
End Function

Private Function ListeMemo(ByVal dernier As Long) As String
    Dim i As Long, t As String
    For i = 0 To dernier
        t = t & Memo(i)
    Next
    ListeMemo = t
End Function

' Racine carree par la methode de Newton. Ni Sqr ni ^ : le premier vrai essai s'est arrete sur une erreur 5 la ou ils servaient.
Private Function RacineCarree(ByVal a As Double) As Double
    Dim r As Double, i As Long
    If a <= 0 Then Exit Function
    r = IIf(a < 1, 1, a)
    For i = 1 To 80
        r = (r + a / r) / 2
    Next
    RacineCarree = r
End Function

Private Function N3(ByVal x As Double) As String
    N3 = Format(x, "0.000")
End Function

Private Function N5(ByVal x As Double) As String
    N5 = Format(x, "0.00000")
End Function

'@PIECES@
' ===========================================================================================
'  PROGRAMME PRINCIPAL : le seul sous-programme sans argument, et le dernier du fichier. C'est a cela que SolidWorks le reconnait.
' ===========================================================================================
Sub main()
    Dim rep As String, i As Long, prem As Long, der As Long, bons As Long, k As Long, t As Double
    Set swApp = Application.SldWorks
    rep = Trim(InputBox(Menu(NB_PIECES), "Pieces du tracker solaire", "1"))
    If rep = "" Then Exit Sub
    If UCase(Left(rep, 1)) = "T" Then
        prem = 1: der = NB_PIECES
    ElseIf InStr(rep, "-") > 1 Then
        k = InStr(rep, "-")
        prem = Val(Left(rep, k - 1)): der = Val(Mid(rep, k + 1))
    Else
        prem = Val(rep): der = prem
    End If
    If prem < 1 Or der > NB_PIECES Or der < prem Then
        MsgBox "Reponse non comprise : " & rep & Chr(13) & "Tape un numero de 1 a " & NB_PIECES & ", ou TOUT."
        Exit Sub
    End If
    Set Maths = swApp.GetMathUtility()
    PreparerDossier DOSSIER_SORTIE
    Preferences True
    Journal "=== " & Format(Now, "dd/mm/yyyy hh:mm") & " - SolidWorks " & swApp.RevisionNumber() & " - macro version " & VERSION & " - pieces " & prem & " a " & der & " ==="
    t = Timer
    For i = prem To der
        If ConstruirePiece(i) Then bons = bons + 1
    Next
    Preferences False
    Journal "        reglages : origine " & MemoOrigine & ", distance " & MemoDistance & ", helice " & MemoHelice & ", balayage " & MemoSens & ", extrusions " & ListeMemo(31)
    Journal "=== " & bons & " piece(s) identique(s) sur " & (der - prem + 1) & ", en " & Format((Timer - t) / 60, "0.0") & " min ==="
    Journal ""
    If NbNonEcrites > 0 Then MsgBox NbNonEcrites & " fichier(s) impossible(s) a enregistrer : ferme les pieces deja ouvertes, puis recommence."
    If bons = der - prem + 1 Then
        MsgBox bons & " piece(s) construite(s), toutes identiques a l'original." & Chr(13) & Chr(13) & "Elles sont dans :" & Chr(13) & Dossier
    Else
        MsgBox bons & " piece(s) identique(s) sur " & (der - prem + 1) & "." & Chr(13) & "Le detail est dans Rapport.txt :" & Chr(13) & Dossier
    End If
End Sub
