' ===========================================================================================
'  PIECES ACHETEES
' ===========================================================================================
' Matiere, masse volumique (kg/m3) et couleur d'une piece achetee.
Private Sub Apparence(ByVal matiere As String, ByVal densite As Double, ByVal teinte As String)
    Dim v As Variant
    MatierePiece = matiere
    JeuEtape = 0: JeuFinal = 0
    v = Couleur(teinte)
    On Error Resume Next
    Doc.Extension.SetUserPreferenceDouble 7, 0, densite
    Doc.MaterialPropertyValues = v
    Err.Clear
End Sub

' SolidWorks mesure mal le volume de certaines pieces : sur une paroi inclinee percee de ronds, il se trompe chaque fois un peu sur la surface. etape : ce qu'on
' accepte alors a chaque fonction (mm3), fin : sur la piece finie, en fraction du volume. Les points de controle, eux, restent exacts a 0,01 mm pres.
Private Sub Souplesse(ByVal etape As Double, ByVal fin As Double)
    JeuEtape = etape: JeuFinal = fin
End Sub

' "rouge vert bleu" -> les neuf nombres d'une couleur de SolidWorks.
Private Function Couleur(ByVal teinte As String) As Variant
    Dim t As Variant, c(8) As Double
    t = Split(teinte, " ")
    c(0) = Val(t(0)): c(1) = Val(t(1)): c(2) = Val(t(2))
    c(3) = 1: c(4) = 1: c(5) = 0.3: c(6) = 0.3: c(7) = 0: c(8) = 0
    Couleur = c
End Function

' Extrusion de b vers a qui s'elargit en s'eloignant (parois inclinees d'une boite moulee). Huit facons de la demander : on garde celle qui donne le bon volume.
Private Sub Evaser(ByVal creuse As Boolean, ByVal a As Double, ByVal b As Double, ByVal angle As Double)
    Dim k As Long, e As Double, sens As Boolean, decInv As Boolean, dedans As Boolean, depart As Long, dec As Double, L As Double, r As Double
    Fermer Esq
    Essais = ""
    L = (b - a) / 1000
    dec = Abs(b) / 1000
    r = angle * 0.0174532925199433
    If dec > 0.0000000001 Then depart = 3
    For k = 0 To 7
        sens = ((k And 1) = 0)
        decInv = ((k And 2) = 0)
        dedans = ((k And 4) = 4)
        Set Nouvelle = Nothing
        Doc.ClearSelection2 True
        EsqFeat.Select2 False, 0
        On Error Resume Next
        If creuse Then
            Set Nouvelle = Doc.FeatureManager.FeatureCut3(True, False, sens, 0, 0, L, L, True, False, dedans, False, r, r, False, False, False, False, False, True, True, True, True, False, depart, dec, decInv)
        Else
            Set Nouvelle = Doc.FeatureManager.FeatureExtrusion3(True, False, sens, 0, 0, L, L, True, False, dedans, False, r, r, False, False, False, False, True, True, True, depart, dec, decInv)
        End If
        Signaler "extrusion inclinee"
        On Error GoTo 0
        Doc.SelectionManager.EnableContourSelection = False
        Doc.ClearSelection2 True
        If Nouvelle Is Nothing Then
            Essais = Essais & " " & k & ":refus"
        Else
            e = Ecart(Doc)
            Essais = Essais & " " & k & ":" & N3(e)
            If e <= 0.05 + 0.00001 * AV Then
                Garder EsqNom
                Exit Sub
            End If
            Supprimer Nouvelle
        End If
    Next
    Err.Raise 1015, , "aucune extrusion inclinee ne convient pour " & EsqNom & " (essais" & Essais & ")"
End Sub

' Le trepied, importe d'un seul bloc. Sans lui, la tete est assemblee quand meme.
Private Sub ImporterTrepied(ByVal source As String)
    Dim d As Object, donnees As Object, e As Long, w As Long, ecartV As Double
    On Error Resume Next
    If Dir(Dossier & "\Trepied.SLDPRT") <> "" Then
        Journal "OK      Trepied : deja la"
        Exit Sub
    End If
    If Dir(source) = "" Then
        Journal "        Trepied.step n'est pas a cote de la macro : la tete est assemblee sans son trepied"
        Exit Sub
    End If
    Err.Clear
    Alertes = ""
    Set donnees = swApp.GetImportFileData(source)
    Signaler "GetImportFileData"
    Set d = swApp.LoadFile4(source, "r", donnees, e)
    Signaler "LoadFile4"
    If d Is Nothing Then Set d = swApp.OpenDoc6(source, 1, 1, "", e, w)
    Signaler "OpenDoc6"
    If d Is Nothing Then
        Journal "ECART   Trepied : import refuse (erreur " & e & ")" & Alertes
        Exit Sub
    End If
    If d.GetType() <> 1 Then
        Journal "ECART   Trepied : importe comme un assemblage, et non comme une piece"
        swApp.CloseDoc d.GetTitle()
        Exit Sub
    End If
    Mesurer d
    ecartV = Abs(MV - VOLUME_TREPIED) / VOLUME_TREPIED
    d.MaterialPropertyValues = Couleur("0.35 0.36 0.38")
    d.Extension.SaveAs Dossier & "\Trepied.SLDPRT", 0, 1, Nothing, e, w
    Journal IIf(ecartV < 0.001 And Dir(Dossier & "\Trepied.SLDPRT") <> "", "OK      ", "ECART   ") & "Trepied : importe, volume " & N3(MV) & " mm3 (original " & N3(VOLUME_TREPIED) & ")" & Alertes
    swApp.CloseDoc d.GetTitle()
End Sub

' ===========================================================================================
'  SOUS-ENSEMBLES : leurs reperes, puis leurs composants poses a la place exacte du modele Python
' ===========================================================================================
Private Function ConstruireGroupe(ByVal g As Long) As Boolean
    On Error GoTo Souci
    Alertes = "": NbAlertes = 0: NbErreurs = 0
    NbComp = 0
    EsqNom = NomDeGroupe(g)
    DebutAssemblage NomDeGroupe(g)
    Reperes g
    Composants g
    ConstruireGroupe = InsererTous(NbComp)
    FixerTous NbComp
    EnregistrerAssemblage NomDeGroupe(g)
    Journal IIf(ConstruireGroupe, "OK      ", "ECART   ") & NomDeGroupe(g) & " : " & Constat & Alertes
    Exit Function
Souci:
    Journal "ECART   " & NomDeGroupe(g) & " : ERREUR " & Err.Number & " : " & Err.Description & " (commande " & Geste & ")" & Alertes
End Function

Private Sub DebutAssemblage(ByVal nom As String)
    Dim modele As String, f As Object, n As Long, k As Long, j As Long, a As Variant
    Set Doc = Nothing
    NomAsm = nom
    Geste = "NewDocument, assemblage"
    modele = swApp.GetUserPreferenceStringValue(9)                ' modele d'assemblage par defaut
    If modele <> "" Then Set Doc = swApp.NewDocument(modele, 0, 0, 0)
    If Doc Is Nothing Then Set Doc = swApp.NewAssembly()
    If Doc Is Nothing Then Err.Raise 1021, , "SolidWorks n'a pas pu creer d'assemblage (modele d'assemblage par defaut absent ?)"
    Geste = "plans de base de l'assemblage"
    Set f = Doc.FirstFeature()
    Do While Not f Is Nothing
        If f.GetTypeName2() = "RefPlane" And n < 3 Then
            k = 2 - n                                             ' d'ordinaire : face (normal a Z), dessus (Y), droite (X)
            On Error Resume Next
            a = Empty
            a = f.GetSpecificFeature2().Transform.ArrayData
            If IsArray(a) Then
                For j = 0 To 2
                    If Abs(a(6 + j)) > 0.9 Then k = j
                Next
            End If
            Err.Clear
            On Error GoTo 0
            Set PlanBase(k) = f
            n = n + 1
        End If
        Set f = f.GetNextFeature()
    Loop
    If n < 3 Then Err.Raise 1002, , "plans de base introuvables"
    For k = 0 To 2
        PlanBase(k).Name = "Plan " & Mid("YZXZXY", 2 * k + 1, 2)
    Next
End Sub

' La derniere fonction d'un genre donne : dans un assemblage, le dossier des contraintes reste toujours a la fin de l'arbre.
Private Function Derniere(ByVal genre As String) As Object
    Dim f As Object
    Set Derniere = Nothing
    Set f = Doc.FirstFeature()
    Do While Not f Is Nothing
        If f.GetTypeName2() = genre Then Set Derniere = f
        Set f = f.GetNextFeature()
    Loop
End Function

' Axe de reference parallele a l'axe d (0 X, 1 Y, 2 Z), la ou se coupent deux plans : a la cote h1 le long de l'axe suivant, h2 le long du troisieme.
Private Sub AxeDe(ByVal nom As String, ByVal d As Long, ByVal h1 As Double, ByVal h2 As Double)
    Dim p(1) As Object, a As Object, v As Variant, essai As Long, k As Long, h As Double, e As Double, i As Long, inverse As Boolean
    For essai = 0 To 3
        For i = 0 To 1
            k = (d + 1 + i) Mod 3
            h = IIf(i = 0, h1, h2)
            If Abs(h) < 0.000001 Then
                Set p(i) = PlanBase(k)
            Else
                inverse = ((h < 0) Xor ((essai And (i + 1)) <> 0))
                Doc.ClearSelection2 True
                PlanBase(k).Select2 False, 0
                Geste = "InsertRefPlane"
                Doc.FeatureManager.InsertRefPlane IIf(inverse, 264, 8), Abs(h) / 1000, 0, 0, 0, 0
                Set p(i) = Derniere("RefPlane")
                p(i).Name = "Plan " & Mid("XYZ", k + 1, 1) & " " & nom
            End If
        Next
        Doc.ClearSelection2 True
        p(0).Select2 False, 0
        p(1).Select2 True, 0
        Geste = "InsertAxis2"
        Doc.InsertAxis2 True
        Doc.ClearSelection2 True
        Set a = Derniere("RefAxis")
        If a Is Nothing Then Err.Raise 1022, , "axe refuse : " & nom
        a.Name = nom
        On Error Resume Next
        v = Empty
        v = a.GetSpecificFeature2().GetRefAxisParams()
        Signaler "GetRefAxisParams"
        On Error GoTo 0
        If Not IsArray(v) Then Exit Sub                           ' illisible : les contraintes diront s'il est mal place
        e = 0
        For i = 0 To 1
            k = (d + 1 + i) Mod 3
            h = IIf(i = 0, h1, h2) / 1000
            e = e + Abs(v(k) - h) + Abs(v(k + 3) - h)
        Next
        If e < 0.000001 Then Exit Sub
        Supprimer a                                               ' un plan est parti de l'autre cote : on recommence
        For i = 1 To 0 Step -1
            If Abs(IIf(i = 0, h1, h2)) >= 0.000001 Then Supprimer p(i)
        Next
    Next
    Err.Raise 1023, , "axe mal place : " & nom
End Sub

' Plan qui passe par le dernier axe cree (de direction X), sa normale a 45 degres sous l'horizontale. Il sert a mesurer l'elevation loin de 0 et de 180 degres, ou une
' contrainte d'angle se retourne. Rend 1 ou -1 selon le sens de sa normale, 0 s'il est refuse.
Private Function PlanIncline(ByVal nom As String) As Long
    Dim axe As Object, f As Object, a As Variant, k As Long, n As Long, avant As Object, s As Double
    Set axe = Derniere("RefAxis")                                 ' l'axe d'elevation vient d'etre cree
    On Error Resume Next
    For k = 0 To 7
        n = IIf(k < 4, 2, 1)                                      ' incline depuis le plan XY, sinon depuis le plan XZ
        Set avant = Derniere("RefPlane")
        Doc.ClearSelection2 True
        If (k And 2) = 0 Then
            axe.Select2 False, 0
            PlanBase(n).Select2 True, 1
            Doc.FeatureManager.InsertRefPlane 4, 0, IIf((k And 1) = 0, 16, 272), 0.785398163397448, 0, 0
        Else
            PlanBase(n).Select2 False, 0
            axe.Select2 True, 1
            Doc.FeatureManager.InsertRefPlane IIf((k And 1) = 0, 16, 272), 0.785398163397448, 4, 0, 0, 0
        End If
        Signaler "plan incline"
        Doc.ClearSelection2 True
        Set f = Derniere("RefPlane")
        If f.Name <> avant.Name Then
            a = Empty
            a = f.GetSpecificFeature2().Transform.ArrayData
            Signaler "repere du plan incline"
            If IsArray(a) Then
                s = (a(7) - a(8)) * 0.707106781186548             ' 1 si la normale est (0, 1, -1) / racine de 2
                If Abs(s) > 0.999999 Then
                    f.Name = nom
                    PlanIncline = IIf(s > 0, 1, -1)
                    Exit Function
                End If
            End If
            Supprimer f
        End If
    Next
End Function

' Un composant de la liste : son fichier, sa couleur et sa place (x y z en mm, puis les images des axes X, Y et Z s'il est tourne).
Private Sub Poser(ByVal fichier As String, ByVal teinte As String, ByVal place As String)
    Dim t As Variant, j As Long
    t = Split(place, " ")
    CompFichier(NbComp) = fichier
    CompTeinte(NbComp) = teinte
    For j = 0 To 2
        CompPose(NbComp, 9 + j) = Val(t(j))
    Next
    For j = 0 To 8
        If UBound(t) >= 11 Then
            CompPose(NbComp, j) = Val(t(3 + j))
        Else
            CompPose(NbComp, j) = IIf(j Mod 4 = 0, 1, 0)
        End If
    Next
    Set CompObj(NbComp) = Nothing
    NbComp = NbComp + 1
End Sub

' La place d'un composant (CompPose) ou d'un sous-ensemble (Voulue), dans la forme que SolidWorks attend : metres, 16 nombres.
Private Function Transformation(ByVal k As Long, ByVal groupe As Boolean) As Object
    Dim m(15) As Double, v As Variant, j As Long
    For j = 0 To 11
        If groupe Then m(j) = Voulue(k, j) Else m(j) = CompPose(k, j)
        If j > 8 Then m(j) = m(j) / 1000
    Next
    m(12) = 1
    v = m
    Set Transformation = Maths.CreateTransform((v))
End Function

' Lit la place d'un composant dans Lue (mm).
Private Function LirePlace(ByVal c As Object) As Boolean
    Dim a As Variant, j As Long
    On Error Resume Next
    a = c.Transform2.ArrayData
    If Not IsArray(a) Then Exit Function
    For j = 0 To 11
        Lue(j) = a(j)
        If j > 8 Then Lue(j) = Lue(j) * 1000
    Next
    LirePlace = (Err.Number = 0)
    Err.Clear
End Function

' Ecart (mm) entre la place d'un composant et celle qu'il doit avoir ; une erreur d'orientation compte comme vue a 100 mm.
Private Function EcartPlace(ByVal k As Long, ByVal groupe As Boolean) As Double
    Dim j As Long, d As Double, v As Double
    EcartPlace = 9999
    If CompObj(k) Is Nothing Then Exit Function
    If Not LirePlace(CompObj(k)) Then Exit Function
    EcartPlace = 0
    For j = 0 To 11
        If groupe Then v = Voulue(k, j) Else v = CompPose(k, j)
        d = Abs(Lue(j) - v) * IIf(j < 9, 100, 1)
        If d > EcartPlace Then EcartPlace = d
    Next
End Function

' Insere tous les composants de la liste d'un seul coup, chacun a sa place ; ceux qui manquent ou qui sont mal places sont repris un par un.
Private Function InsererTous(ByVal nb As Long) As Boolean
    Dim noms() As String, places() As Double, reps() As String, v1 As Variant, v2 As Variant, v3 As Variant, r As Variant
    Dim i As Long, j As Long, n As Long, e As Double, pire As Double, repris As Long, manque As String
    ReDim noms(nb - 1)
    ReDim reps(nb - 1)
    ReDim places(16 * nb - 1)
    For i = 0 To nb - 1
        noms(i) = Dossier & "\" & CompFichier(i)
        reps(i) = ""
        For j = 0 To 11
            places(16 * i + j) = CompPose(i, j)
            If j > 8 Then places(16 * i + j) = places(16 * i + j) / 1000
        Next
        places(16 * i + 12) = 1
    Next
    v1 = noms: v2 = places: v3 = reps
    Geste = "AddComponents3"
    On Error Resume Next
    r = Empty
    r = Doc.AddComponents3((v1), (v2), (v3))
    Signaler "AddComponents3"
    If IsArray(r) Then
        For i = 0 To UBound(r)
            If i < nb Then Set CompObj(i) = r(i)
        Next
    End If
    Signaler "composants inseres"
    For i = 0 To nb - 1
        If Not CompObj(i) Is Nothing Then                         ' SolidWorks les a-t-il rendus dans le meme ordre ?
            If Not BonFichier(CompObj(i), CompFichier(i)) Then Set CompObj(i) = Nothing
        End If
    Next
    Err.Clear
    Geste = "AddComponent5"
    For i = 0 To nb - 1
        e = EcartPlace(i, False)
        If e > 0.00001 Then
            repris = repris + 1
            Reprendre i
            e = EcartPlace(i, False)
        End If
        If CompObj(i) Is Nothing Then
            manque = manque & " " & CompFichier(i)
        Else
            n = n + 1
            If e > pire Then pire = e
        End If
    Next
    Err.Clear
    Constat = n & " composants sur " & nb & ", ecart de place maxi " & N5(pire) & " mm" & IIf(repris > 0, ", " & repris & " repris un par un", "") & IIf(manque <> "", ", absents :" & manque, "")
    InsererTous = (n = nb And pire < 0.0001)
End Function

Private Function BonFichier(ByVal c As Object, ByVal fichier As String) As Boolean
    Dim s As String
    On Error Resume Next
    s = c.GetPathName()
    BonFichier = (UCase(Right(s, Len(fichier) + 1)) = UCase("\" & fichier))
End Function

' Un composant seul : on l'ouvre, on l'insere s'il n'y est pas, puis on le met a sa place.
Private Sub Reprendre(ByVal i As Long)
    Dim d As Object, e As Long, w As Long, x As Object, k As Long, chemin As String, p0 As Double, p1 As Double, p2 As Double
    On Error Resume Next
    If CompObj(i) Is Nothing Then
        chemin = Dossier & "\" & CompFichier(i)
        If Dir(chemin) = "" Then Exit Sub
        Set d = swApp.OpenDoc6(chemin, IIf(UCase(Right(chemin, 3)) = "ASM", 2, 1), 1, "", e, w)
        Signaler "OpenDoc6"
        swApp.ActivateDoc3 NomAsm, False, 2, e
        p0 = CompPose(i, 9) / 1000: p1 = CompPose(i, 10) / 1000: p2 = CompPose(i, 11) / 1000
        Set CompObj(i) = Doc.AddComponent5(chemin, 0, "", False, "", p0, p1, p2)
        Signaler "AddComponent5"
        If Not d Is Nothing Then swApp.CloseDoc d.GetTitle()
    End If
    If CompObj(i) Is Nothing Then Exit Sub
    If EcartPlace(i, False) < 0.00001 Then Exit Sub
    Libre CompObj(i)
    Set x = Transformation(i, False)
    For k = MemoPlacer To 2
        Deplacer CompObj(i), x, k
        If EcartPlace(i, False) < 0.00001 Then
            MemoPlacer = k
            Exit For
        End If
    Next
End Sub

' Donne une nouvelle place a un composant. Trois commandes, selon la version de SolidWorks.
Private Sub Deplacer(ByVal c As Object, ByVal x As Object, ByVal facon As Long)
    Dim r As Boolean
    On Error Resume Next
    Select Case facon
        Case 0: r = c.SetTransformAndSolve3(x, True)
        Case 1: r = c.SetTransformAndSolve2(x)
        Case 2
            CallByName c, "Transform2", 4, x
            Doc.EditRebuild3
    End Select
    NoteDeplacer = facon & ":" & IIf(Err.Number = 0, IIf(r Or facon = 2, "oui", "non"), "erreur " & Err.Number)
    Err.Clear
End Sub

Private Sub Libre(ByVal c As Object)
    On Error Resume Next
    If Not c.IsFixed() Then Exit Sub
    Doc.ClearSelection2 True
    c.Select2 False, 0
    Doc.UnfixComponent
    Doc.ClearSelection2 True
    Err.Clear
End Sub

' Les composants d'un sous-ensemble ne bougent pas entre eux : ils sont fixes a leur place, et recoivent leur couleur.
Private Sub FixerTous(ByVal nb As Long)
    Dim i As Long, suite As Boolean, n As Long, v As Variant
    On Error Resume Next
    Geste = "FixComponent"
    Doc.ClearSelection2 True
    For i = 0 To nb - 1
        If Not CompObj(i) Is Nothing Then
            CompObj(i).Select2 suite, 0
            suite = True
        End If
    Next
    Doc.FixComponent
    Doc.ClearSelection2 True
    Signaler "FixComponent"
    For i = 0 To nb - 1
        If Not CompObj(i) Is Nothing Then
            If CompObj(i).IsFixed() Then n = n + 1
            If CompTeinte(i) <> "" Then
                v = Couleur(CompTeinte(i))
                CompObj(i).MaterialPropertyValues = v
            End If
        End If
    Next
    Err.Clear
    If n < nb Then Alerter (nb - n) & " composant(s) non fixe(s)"
End Sub

Private Sub EnregistrerAssemblage(ByVal nom As String)
    Dim chemin As String, ancien As String, n As Long, e As Long, w As Long
    On Error Resume Next
    chemin = Dossier & "\" & nom & ".SLDASM"
    If Dir(chemin) <> "" Then                                     ' comme les pieces : l'ancien fichier est mis de cote, jamais ecrase
        ancien = Dossier & "\Anciennes versions"
        If Dir(ancien, 16) = "" Then MkDir ancien
        For n = 1 To 9999
            If Dir(ancien & "\" & nom & " " & n & ".SLDASM") = "" Then Exit For
        Next
        Name chemin As ancien & "\" & nom & " " & n & ".SLDASM"
    End If
    Err.Clear
    Geste = "SaveAs, assemblage"
    If Not Doc.Extension.SaveAs(chemin, 0, 1, Nothing, e, w) Then Doc.SaveAs3 chemin, 0, 1
    Signaler "SaveAs, assemblage"
    If Dir(chemin) = "" Then
        NbNonEcrites = NbNonEcrites + 1
        Alerter "fichier non enregistre (erreur " & e & ") : " & nom
    End If
End Sub

' ===========================================================================================
'  ASSEMBLAGE COMPLET : deux pivots pour viser le soleil, un pivot pour chaque vis sans fin, et deux engrenages
' ===========================================================================================
' Places voulues des cinq sous-ensembles pour un azimut et une elevation, en degres. Pivot(k) est la place du sous-ensemble k dans la tete, son axe de
' rotation le long de son propre axe X. Le modele Python a l'axe Z vers le haut, SolidWorks l'axe Y : a la fin, tout est redresse, le panneau vers l'avant.
Private Sub Viseur(ByVal az As Double, ByVal el As Double)
    Dim k As Long, i As Long, j As Long, c As Double, s As Double, a As Double, m(3, 2) As Double, x As Double, y As Double
    Azimut = az: Elevation = el
    For k = 0 To 4
        a = 0
        If k = 2 Then a = el - 90
        If k = 3 Then a = 90 + RAPPORT * az
        If k = 4 Then a = 90 - RAPPORT * el
        c = Cos(a * DEGRE): s = Sin(a * DEGRE)
        For j = 0 To 2
            m(0, j) = Pivot(k, j)
            m(1, j) = c * Pivot(k, 3 + j) + s * Pivot(k, 6 + j)
            m(2, j) = c * Pivot(k, 6 + j) - s * Pivot(k, 3 + j)
            m(3, j) = Pivot(k, 9 + j)
        Next
        c = 1: s = 0
        If k > 0 Then
            c = Cos(az * DEGRE): s = Sin(az * DEGRE)
        End If
        For i = 0 To 3
            x = c * m(i, 0) - s * m(i, 1)
            y = s * m(i, 0) + c * m(i, 1)
            Voulue(k, 3 * i) = -x
            Voulue(k, 3 * i + 1) = m(i, 2)
            Voulue(k, 3 * i + 2) = y
        Next
    Next
End Sub

' Le plus grand ecart de place des sous-ensembles 0 a dernier.
Private Function EcartGroupes(ByVal dernier As Long) As Double
    Dim k As Long, e As Double
    For k = 0 To dernier
        e = EcartPlace(k, True)
        If e > EcartGroupes Then EcartGroupes = e
    Next
End Function

' Angle dont le sous-ensemble k a tourne autour de son axe, par rapport a la tete (degres, de -180 a 180). Derive : ce que son pivot laisse echapper (mm).
Private Function AngleLu(ByVal k As Long) As Double
    Dim t(11) As Double, b(3, 2) As Double, i As Long, j As Long, n As Long, c As Double, s As Double, v As Double
    Derive = 9999
    If Not LirePlace(CompObj(1)) Then Exit Function
    For i = 0 To 11
        t(i) = Lue(i)
    Next
    For i = 0 To 3                                                ' le repere du pivot, emporte par la tete
        For j = 0 To 2
            v = 0
            For n = 0 To 2
                v = v + Pivot(k, 3 * i + n) * t(3 * n + j)
            Next
            b(i, j) = v + IIf(i = 3, t(9 + j), 0)
        Next
    Next
    If Not LirePlace(CompObj(k)) Then Exit Function
    Derive = 0
    For j = 0 To 2
        c = c + Lue(3 + j) * b(1, j)
        s = s + Lue(3 + j) * b(2, j)
        v = Abs(Lue(j) - b(0, j)) * 100 + Abs(Lue(9 + j) - b(3, j))
        If v > Derive Then Derive = v
    Next
    AngleLu = Atan2(s, c) / DEGRE
End Function

Private Function Atan2(ByVal y As Double, ByVal x As Double) As Double
    If Abs(x) >= Abs(y) Then
        If x = 0 Then Exit Function
        Atan2 = Atn(y / x)
        If x < 0 Then Atan2 = Atan2 + IIf(y < 0, -1, 1) * 180 * DEGRE
    Else
        Atan2 = IIf(y < 0, -1, 1) * 90 * DEGRE - Atn(x / y)
    End If
End Function

' Ramene un angle entre -180 et 180 degres.
Private Function Ramene(ByVal a As Double) As Double
    Ramene = a - 360 * Int((a + 180) / 360)
End Function

' Demande a SolidWorks d'amener le sous-ensemble k a sa place voulue, en respectant les contraintes.
Private Sub Amener(ByVal k As Long)
    Deplacer CompObj(k), Transformation(k, True), MemoPlacer
End Sub

' Tourne la tete puis le panneau jusqu'a une position, par pas.
Private Sub Aller(ByVal az As Double, ByVal el As Double, ByVal pas As Double)
    Dim n As Long, i As Long, a0 As Double, e0 As Double, d As Double
    a0 = Azimut: e0 = Elevation
    d = Abs(az - a0)
    If Abs(el - e0) > d Then d = Abs(el - e0)
    n = Int(d / pas) + 1
    For i = 1 To n
        Viseur a0 + (az - a0) * i / n, e0 + (el - e0) * i / n
        If Abs(az - a0) > 0 Then Amener 1
        If Abs(el - e0) > 0 Or EcartPlace(2, True) > 0.00001 Then Amener 2
    Next
End Sub

' Remet tout a la position de depart, vis comprises. Une butee ou un engrenage peut retenir le panneau : on l'incline alors autrement.
Private Sub RetourDepart(ByVal az As Double, ByVal el As Double)
    Dim k As Long, ok As Boolean
    Viseur az, el
    For k = 1 To 4
        If EcartPlace(k, True) > 0.00001 Then Amener k
        If k = 2 And SensButees <> 0 And MemoIncliner >= 0 Then
            If EcartPlace(2, True) > 0.001 Then
                ok = Incliner(az, el, True)
                Viseur az, el
            End If
        End If
    Next
End Sub

' Designe un plan ou un axe d'un sous-ensemble, par son nom complet ; sinon, par la fonction elle-meme.
Private Function Viser(ByVal entite As String, ByVal k As Long, ByVal ajoute As Boolean) As Boolean
    Dim essai As Long, f As Object
    On Error Resume Next
    For essai = MemoViser To 1
        If essai = 0 Then
            Viser = Doc.Extension.SelectByID2(entite & "@" & CompObj(k).Name2 & "@" & NomAsm, IIf(Left(entite, 3) = "Axe", "AXIS", "PLANE"), 0, 0, 0, ajoute, 1, Nothing, 0)
        Else
            Set f = Nothing
            Set f = CompObj(k).FeatureByName(entite)
            If Not f Is Nothing Then Viser = f.Select2(ajoute, 1)
        End If
        Signaler "choix de " & entite
        If Viser Then
            MemoViser = essai
            Exit Function
        End If
    Next
End Function

' Une contrainte entre deux reperes deja en place. Rien ne doit bouger quand on la pose ; sinon on essaie un autre alignement. inverse, num et den : engrenages.
' angle, maxi, mini : butees (radians).
Private Function Contraindre(ByVal nom As String, ByVal genre As Long, ByVal e1 As String, ByVal k1 As Long, ByVal e2 As String, ByVal k2 As Long, ByVal inverse As Boolean, ByVal num As Double, ByVal den As Double, ByVal angle As Double, ByVal maxi As Double, ByVal mini As Double) As Boolean
    Dim al As Long, m As Object, e As Long, d As Double, vus As Boolean, panne As Long
    Essais = ""
    For al = 2 To 0 Step -1                                       ' 2 : le plus proche, 1 : opposes, 0 : alignes
        Set m = Nothing
        Set Posee = Nothing
        e = -1
        Doc.ClearSelection2 True
        vus = Viser(e1, k1, False)
        If vus Then vus = Viser(e2, k2, True)
        If Not vus Then
            Essais = Essais & " repere introuvable"
            Exit For
        End If
        On Error Resume Next
        Set m = Doc.AddMate5(genre, al, inverse, 0, 0, 0, num, den, angle, maxi, mini, False, False, 0, e)
        Signaler "AddMate5"
        Doc.ClearSelection2 True
        If Not m Is Nothing Then
            Set Posee = DerniereContrainte(0)
            Doc.EditRebuild3
            panne = 0
            If Not Posee Is Nothing Then panne = Posee.GetErrorCode()      ' une contrainte impossible est gardee, avec une croix rouge
            Signaler "GetErrorCode"
            d = EcartGroupes(4)
            Essais = Essais & " " & al & ":" & N5(d) & IIf(e > 1, "/" & e, "") & IIf(panne <> 0, "/panne " & panne, "")
            If d < 0.005 And e <= 1 And panne = 0 Then
                If Not Posee Is Nothing Then Posee.Name = nom
                Err.Clear
                Contraindre = True
                Exit Function
            End If
            If Not Posee Is Nothing Then Supprimer Posee
            RetourDepart Azimut, Elevation
            If genre = 10 Then Exit For                           ' un engrenage n'a pas d'alignement
        Else
            Essais = Essais & " " & al & ":refus" & IIf(e > 1, " " & e, "")
        End If
        Err.Clear
        On Error GoTo 0
    Next
    Doc.ClearSelection2 True
End Function

' La derniere contrainte, pour lui donner un nom ou la retirer : SolidWorks la rend, sinon on la cherche dans le dossier des contraintes.
Private Function DerniereContrainte(ByVal facon As Long) As Object
    Dim f As Object, s As Object
    On Error Resume Next
    Set DerniereContrainte = Nothing
    If facon = 0 Then Set f = Doc.Extension.GetLastFeatureAdded()
    If Not f Is Nothing Then
        If Left(f.GetTypeName2(), 4) = "Mate" And f.GetTypeName2() <> "MateGroup" Then
            Set DerniereContrainte = f
            Err.Clear
            Exit Function
        End If
    End If
    Err.Clear
    Set s = Derniere("MateGroup").GetFirstSubFeature()
    Do While Not s Is Nothing
        Set DerniereContrainte = s
        Set s = s.GetNextSubFeature()
        If Err.Number <> 0 Then Exit Do
    Loop
    Err.Clear
End Function

' Un pivot : les deux axes confondus, et deux plans confondus pour qu'il ne glisse pas le long de son axe.
Private Function Pivoter(ByVal nom As String, ByVal axe1 As String, ByVal k1 As Long, ByVal plan1 As String, ByVal axe2 As String, ByVal k2 As Long, ByVal plan2 As String) As Boolean
    Dim a As Boolean, b As Boolean, t As String
    a = Contraindre(nom & " axe", 0, axe1, k1, axe2, k2, False, 1, 1, 0, 0, 0)
    t = Essais
    b = Contraindre(nom & " plan", 0, plan1, k1, plan2, k2, False, 1, 1, 0, 0, 0)
    Pivoter = a And b
    Journal IIf(Pivoter, "OK      ", "ECART   ") & nom & IIf(Pivoter, " : axe et plan poses", " : essais axe" & t & ", plan" & Essais)
End Function

' La commande qui deplace un sous-ensemble en respectant les contraintes : on essaie de tourner la tete de 20 degres, et de revenir.
Private Function ChercherDeplacement(ByVal az As Double, ByVal el As Double) As Boolean
    Dim k As Long, e As Double, t As String
    For k = MemoPlacer To 2
        MemoPlacer = k
        Viseur az + 20, el
        Amener 1
        e = EcartPlace(1, True)
        t = t & " " & NoteDeplacer & " " & N5(e)
        Viseur az, el
        Amener 1
        If e < 0.01 And EcartPlace(1, True) < 0.01 Then
            ChercherDeplacement = True
            Exit For
        End If
    Next
    RetourDepart az, el
    If Not ChercherDeplacement Then Journal "ECART   deplacement : aucune commande ne tourne la tete (" & Trim(t) & ")"
End Function

' Va a une position, et verifie que tout y est : la tete et le panneau a leur place exacte, et les deux vis toujours dans leurs pivots.
Private Function EssayerPosition(ByVal az As Double, ByVal el As Double) As Boolean
    Dim e As Double, a As Double, p As Double
    Aller az, el, 15
    Doc.EditRebuild3                                              ' les pieces voisines suivent parfois seulement a la reconstruction
    e = EcartGroupes(2)
    a = AngleLu(3)
    p = Derive
    a = AngleLu(4)
    If Derive > p Then p = Derive
    EssayerPosition = (e < 0.01 And p < 0.01)
    Journal IIf(EssayerPosition, "OK      ", "ECART   ") & "mouvement : azimut " & az & ", elevation " & el & IIf(EssayerPosition, " : atteint, ecart ", " : non atteint, ecart ") & N5(e) & " mm, pivots des vis " & N5(p) & " mm"
    Photo "Vue azimut " & az & " elevation " & el
End Function

Private Sub Photo(ByVal nom As String)
    Dim e As Long, w As Long
    On Error Resume Next
    Doc.ShowNamedView2 "", 7
    Doc.ViewZoomtofit2
    Doc.Extension.SaveAs Dossier & "\" & nom & ".jpg", 0, 1, Nothing, e, w
    Err.Clear
End Sub

' Fait glisser un sous-ensemble jusqu'a sa place voulue, comme a la souris. Le mouvement demande part de la place actuelle.
Private Sub Glisser(ByVal k As Long)
    Dim o As Object, m(15) As Double, v As Variant, x As Object, i As Long, j As Long, n As Long, s As Double, r As Boolean
    If Not LirePlace(CompObj(k)) Then Exit Sub
    For i = 0 To 2
        For j = 0 To 2
            s = 0
            For n = 0 To 2
                s = s + Lue(3 * n + i) * Voulue(k, 3 * n + j)
            Next
            m(3 * i + j) = s
        Next
    Next
    s = RacineCarree(m(0) * m(0) + m(1) * m(1) + m(2) * m(2))     ' on la redresse : sinon, l'erreur d'arrondi double a chaque pas
    For j = 0 To 2
        m(j) = m(j) / s
    Next
    s = m(0) * m(3) + m(1) * m(4) + m(2) * m(5)
    For j = 0 To 2
        m(3 + j) = m(3 + j) - s * m(j)
    Next
    s = RacineCarree(m(3) * m(3) + m(4) * m(4) + m(5) * m(5))
    For j = 0 To 2
        m(3 + j) = m(3 + j) / s
    Next
    m(6) = m(1) * m(5) - m(2) * m(4)
    m(7) = m(2) * m(3) - m(0) * m(5)
    m(8) = m(0) * m(4) - m(1) * m(3)
    For j = 0 To 2
        m(9 + j) = (Voulue(k, 9 + j) - Lue(9) * m(j) - Lue(10) * m(3 + j) - Lue(11) * m(6 + j)) / 1000
    Next
    m(12) = 1
    v = m
    Set x = Maths.CreateTransform((v))
    On Error Resume Next
    Doc.ClearSelection2 True
    Set o = Doc.GetDragOperator()
    r = o.AddComponent(CompObj(k), False)
    o.CollisionDetectionEnabled = False
    o.DynamicClearanceEnabled = False
    o.TransformType = 1                                           ' rotation
    o.DragMode = 2                                                ' comme dans l'exemple de la documentation
    r = o.BeginDrag()
    r = o.Drag(x)
    r = o.EndDrag()
    Signaler "DragOperator"
    Doc.EditRebuild3
    Err.Clear
End Sub

' Amene le panneau a une elevation, en laissant SolidWorks deplacer tout ce qui lui est lie. Avec SetTransformAndSolve, il ramene le panneau ou il etait des qu'une
' butee ou un engrenage le tient (vu dans SolidWorks 2026). Deux autres moyens : une contrainte d'angle provisoire, retiree ensuite (facons 0 a 5 : trois
' alignements, a l'endroit puis retournes), et le glisser de la souris (facon 6). Rend True s'il y arrive sans erreur ; AngleVis est alors l'angle de la vis
' d'elevation. tenace : essayer toutes les facons, et pas seulement les deux plus sures.
Private Function Incliner(ByVal az As Double, ByVal el As Double, ByVal tenace As Boolean) As Boolean
    Dim essai As Long, k As Long, i As Long, n As Long, e0 As Double, ok As Boolean
    NoteIncliner = ""
    If SensButees = 0 Then Exit Function
    e0 = Elevation
    For essai = 0 To IIf(tenace, 7, 1)
        k = essai - 2
        If essai = 0 Then k = MemoIncliner
        If essai = 1 Then k = 6
        If essai = 0 Or k <> MemoIncliner Then
            If k = 6 Then
                n = Int(Abs(el - e0) / 5) + 1
                For i = 1 To n
                    Viseur az, e0 + (el - e0) * i / n
                    Glisser 2
                Next
                AngleVis = AngleLu(4)
                ok = (EcartPlace(2, True) < 0.01)
                NoteIncliner = NoteIncliner & " 6:" & N3(EcartPlace(2, True))
            Else
                Viseur az, el
                ok = InclinerPar(k, IIf(SensButees > 0, 45 + el, 135 - el) * DEGRE)
            End If
            If ok Then
                MemoIncliner = k
                Incliner = True
                Exit Function
            End If
            Viseur az, e0                                         ' rate : on revient d'ou on vient
            Amener 2
        End If
    Next
End Function

Private Function InclinerPar(ByVal k As Long, ByVal a As Double) As Boolean
    Dim m As Object, f As Object, e As Long, panne As Long, d As Double, vus As Boolean
    Doc.ClearSelection2 True
    vus = Viser("Plan XY", 2, False)
    If vus Then vus = Viser("Plan des butees", 1, True)
    If Not vus Then Exit Function
    d = 9999: panne = 0: e = -1
    On Error Resume Next
    Set m = Doc.AddMate5(6, 2 - (k Mod 3), (k > 2), 0, 0, 0, 1, 1, a, a, a, False, False, 0, e)
    Signaler "AddMate5, angle provisoire"
    Doc.ClearSelection2 True
    If Not m Is Nothing Then
        Set f = DerniereContrainte(0)
        Doc.EditRebuild3
        If Not f Is Nothing Then panne = f.GetErrorCode()
        Signaler "GetErrorCode"
        d = EcartPlace(2, True)
        AngleVis = AngleLu(4)
        If Not f Is Nothing Then Supprimer f
        Doc.EditRebuild3
    End If
    Err.Clear
    On Error GoTo 0
    NoteIncliner = NoteIncliner & " " & k & ":" & IIf(m Is Nothing, "refus", N3(d)) & IIf(panne <> 0, "/panne " & panne, "") & IIf(e > 1, "/" & e, "")
    InclinerPar = (d < 0.01 And panne = 0)
End Function

' Butees d'elevation : l'angle entre le panneau et le plan incline reste entre deux valeurs. Gardees seulement si le panneau bouge entre elles, et pas au-dela.
Private Sub Buter(ByVal az As Double, ByVal el As Double, ByVal sens As Long)
    Dim a As Double, t As String, k As Long, dedans As Boolean, dehors As Boolean, butee As Object
    If sens = 0 Then
        Journal "        butees d'elevation : non posees, SolidWorks refuse le plan incline"
        Exit Sub
    End If
    a = IIf(sens > 0, 45 + el, 135 - el)
    For k = 0 To 1
        If Contraindre("Butees elevation", 6, "Plan XY", 2, "Plan des butees", 1, (k = 1), 1, 1, a * DEGRE, (45 + BUTEE_HAUTE) * DEGRE, (45 + BUTEE_BASSE) * DEGRE) Then
            Set butee = Posee
            dedans = Incliner(az, 85, True)
            t = t & " " & k & ": a 85" & NoteIncliner
            If dedans Then
                dedans = Incliner(az, 5, True)
                t = t & ", a 5" & NoteIncliner
            End If
            If dedans Then
                dehors = Incliner(az, BUTEE_BASSE - 6, False)     ' au-dela de la butee : il ne doit pas y arriver
                t = t & ", dehors" & NoteIncliner
            End If
            If Incliner(az, el, True) And dedans And Not dehors Then
                Journal "OK      butees d'elevation : de " & BUTEE_BASSE & " a " & BUTEE_HAUTE & " degres"
                Exit Sub
            End If
            If Not butee Is Nothing Then Supprimer butee
            RetourDepart az, el
        Else
            t = t & " " & k & ":" & Essais
        End If
    Next
    Journal "        butees d'elevation : non posees (essais" & t & ")"
End Sub

' Engrenage vis sans fin et roue : 132 tours de vis pour un tour. On bouge un peu la tete (mobile = 1) ou le panneau (mobile = 2), et la vis doit tourner du bon
' angle dans le bon sens. Quatre facons de donner le rapport, avec la roue (la couronne fixe, ou le secteur du panneau) ; puis quatre autres, avec la tete elle-meme
' pour l'azimut, et d'un angle plus petit pour l'elevation. Si rien ne convient, la contrainte est retiree et la vis tourne seule.
Private Sub Engrener(ByVal nom As String, ByVal vis As Long, ByVal axeRoue As String, ByVal roue As Long, ByVal roue2 As Long, ByVal mobile As Long, ByVal az As Double, ByVal el As Double)
    Dim k As Long, a0 As Double, a1 As Double, voulu As Double, t As String, n As Double, d As Double, petit As Double, ok As Boolean, lien As Object
    For k = 0 To 7
        n = IIf((k And 2) = 0, 1, RAPPORT)
        d = IIf((k And 2) = 0, RAPPORT, 1)
        petit = IIf(mobile = 2 And k > 3, 0.1, 0.5)
        voulu = IIf(mobile = 1, 1, -1) * RAPPORT * petit
        If Contraindre(nom, 10, "Axe vis", vis, axeRoue, IIf(k < 4, roue, roue2), ((k And 1) = 1), n, d, 0, 0, 0) Then
            Set lien = Posee
            a0 = AngleLu(vis)
            If mobile = 2 And MemoIncliner >= 0 Then
                ok = Incliner(az, el + petit, False)
                a1 = AngleVis
                t = t & " " & k & ":" & N3(Ramene(a1 - a0)) & NoteIncliner
            Else
                Viseur az + IIf(mobile = 1, petit, 0), el + IIf(mobile = 2, petit, 0)
                Amener mobile
                Doc.EditRebuild3
                a1 = AngleLu(vis)
                ok = (EcartPlace(mobile, True) < 0.01)
                t = t & " " & k & ":" & N3(Ramene(a1 - a0)) & IIf(ok, "", " sans bouger")
            End If
            If ok And Abs(Ramene(a1 - a0 - voulu)) < 0.1 Then
                If mobile = 2 And MemoIncliner >= 0 Then
                    ok = Incliner(az, el, True)
                Else
                    Viseur az, el
                    Amener mobile
                End If
                If EcartGroupes(4) > 0.02 Then RetourDepart az, el
                Journal "OK      " & nom & " : la vis tourne de " & N3(Ramene(a1 - a0)) & " degres pour " & petit & " degre de la tete (attendu " & N3(voulu) & ")"
                Exit Sub
            End If
            If Not lien Is Nothing Then Supprimer lien
            RetourDepart az, el
        Else
            t = t & " " & k & ":" & Essais
        End If
    Next
    Journal "        " & nom & " : non pose, la vis tourne seule (essais" & t & ", attendu " & N3(voulu) & ")"
End Sub

Private Function AssemblerTout(ByVal nom As String) As Boolean
    Dim k As Long, j As Long, ok As Boolean, e As Double, e1 As Long, e2 As Long, bouge As Boolean, bougeA As Boolean
    On Error GoTo Souci
    Alertes = "": NbAlertes = 0: NbErreurs = 0
    EsqNom = nom
    DebutAssemblage nom
    NbComp = 0
    Viseur AZ_DEPART, EL_DEPART
    For k = 0 To 4
        Poser NomDeGroupe(k + 1) & ".SLDASM", "", "0 0 0"
        For j = 0 To 11
            CompPose(k, j) = Voulue(k, j)
        Next
    Next
    ok = InsererTous(NbComp)
    Journal IIf(ok, "OK      ", "ECART   ") & nom & " : " & Constat & Alertes
    Alertes = ""
    If CompObj(0) Is Nothing Or CompObj(1) Is Nothing Or CompObj(2) Is Nothing Then Err.Raise 1031, , "un sous-ensemble manque"
    For k = 1 To 4
        Libre CompObj(k)
    Next
    Doc.ClearSelection2 True
    CompObj(0).Select2 False, 0
    Doc.FixComponent                                              ' la base ne bouge pas
    EnregistrerAssemblage nom
    ok = Pivoter("Pivot azimut", "Axe azimut", 1, "Plan XY", "Axe azimut", 0, "Plan XY") And ok
    ok = Pivoter("Pivot elevation", "Axe elevation", 2, "Plan YZ", "Axe elevation", 1, "Plan YZ") And ok
    ok = Pivoter("Pivot vis azimut", "Axe vis", 3, "Plan YZ", "Axe vis azimut", 1, "Plan YZ") And ok
    ok = Pivoter("Pivot vis elevation", "Axe vis", 4, "Plan YZ", "Axe vis elevation", 1, "Plan XZ") And ok
    bouge = ChercherDeplacement(AZ_DEPART, EL_DEPART)
    If bouge Then
        ok = EssayerPosition(60, 20) And ok
        ok = EssayerPosition(-120, 80) And ok
        ok = EssayerPosition(AZ_DEPART, EL_DEPART) And ok
        RetourDepart AZ_DEPART, EL_DEPART
        Engrener "Engrenage azimut", 3, "Axe azimut", 0, 1, 1, AZ_DEPART, EL_DEPART
        If Incliner(AZ_DEPART, 60, True) Then bougeA = Incliner(AZ_DEPART, EL_DEPART, True)
        Journal "        inclinaison du panneau : " & IIf(bougeA, "oui, facon " & MemoIncliner, "non (essais" & NoteIncliner & ")")
        If Not bougeA Then
            MemoIncliner = -1                                     ' les essais d'elevation se feront avec l'autre commande
            RetourDepart AZ_DEPART, EL_DEPART
        Else
            Buter AZ_DEPART, EL_DEPART, SensButees
        End If
        Engrener "Engrenage elevation", 4, "Axe elevation", 2, 2, 2, AZ_DEPART, EL_DEPART
    End If
    If EcartGroupes(4) > 0.02 Then RetourDepart AZ_DEPART, EL_DEPART
    Viseur AZ_DEPART, EL_DEPART
    Doc.ForceRebuild3 True                                        ' l'assemblage seulement : les pieces sont deja verifiees
    e = EcartGroupes(4)
    ok = ok And bouge And e < 0.02
    Journal IIf(e < 0.02, "OK      ", "ECART   ") & "position finale : azimut " & AZ_DEPART & ", elevation " & EL_DEPART & ", ecart " & N5(e) & " mm" & Alertes
    Doc.ClearSelection2 True
    Doc.ShowNamedView2 "", 7
    Doc.ViewZoomtofit2
    On Error Resume Next
    If Not Doc.Save3(1, e1, e2) Then
        NbNonEcrites = NbNonEcrites + 1
        Journal "ECART   " & nom & " : pas enregistre apres les contraintes (erreur " & e1 & ")"
        ok = False
    End If
    AssemblerTout = ok
    Exit Function
Souci:
    Journal "ECART   " & nom & " : ERREUR " & Err.Number & " : " & Err.Description & " (commande " & Geste & ")" & Alertes
End Function

' ===========================================================================================
'  VERIFICATIONS AVANT DE COMMENCER
' ===========================================================================================
' Les pieces imprimees doivent deja etre la, et aucun fichier du dossier ne doit etre ouvert. Rend la phrase a afficher, ou rien si tout va bien.
Private Function Empechement(ByVal liste As String) As String
    Dim t As Variant, i As Long, n As Long, manque As String, ouvert As String, d As Object, k As Long
    t = Split(liste, " ")
    For i = 0 To UBound(t)
        If Dir(Dossier & "\" & t(i) & ".SLDPRT") = "" Then
            n = n + 1
            If n < 6 Then manque = manque & " " & t(i)
        End If
    Next
    If n > 0 Then
        Empechement = "Il manque " & n & " piece(s) imprimee(s) :" & manque & IIf(n > 5, "...", "") & Chr(13) & Chr(13) & "Cette macro doit etre dans le meme dossier que Construire_pieces.swb, a cote du dossier " & DOSSIER_SORTIE & ". Lance d'abord Construire_pieces et reponds TOUT."
        Exit Function
    End If
    On Error Resume Next
    For k = 1 To 6
        Set d = Nothing
        Set d = swApp.GetOpenDocumentByName(Dossier & "\" & NomDeGroupe(k) & ".SLDASM")
        If Not d Is Nothing Then ouvert = ouvert & " " & NomDeGroupe(k)
    Next
    For i = 0 To UBound(t)
        Set d = Nothing
        Set d = swApp.GetOpenDocumentByName(Dossier & "\" & t(i) & ".SLDPRT")
        If Not d Is Nothing Then ouvert = ouvert & " " & t(i)
    Next
    Err.Clear
    If ouvert <> "" Then Empechement = "Ferme d'abord ces fichiers dans SolidWorks (Fenetre > Fermer tout), puis recommence :" & Left(ouvert, 300)
End Function

Private Sub PreferencesAssemblage(ByVal debut As Boolean)
    Dim num As Variant, i As Long
    On Error Resume Next
    num = Array(226, 691, 291, 690)                               ' page Inserer des composants a chaque nouvel assemblage, 3D Interconnect, diagnostics d'import
    For i = 0 To 3
        If debut Then
            PrefsAsm(i) = swApp.GetUserPreferenceToggle(num(i))
            swApp.SetUserPreferenceToggle num(i), False
        Else
            swApp.SetUserPreferenceToggle num(i), PrefsAsm(i)
        End If
    Next
    If debut Then                                                 ' un fichier STEP a plusieurs corps reste une seule piece
        PrefImport = swApp.GetUserPreferenceIntegerValue(579)
        swApp.SetUserPreferenceIntegerValue 579, 2
    Else
        swApp.SetUserPreferenceIntegerValue 579, PrefImport
    End If
    Err.Clear
End Sub

'@DONNEES@
' ===========================================================================================
'  PROGRAMME PRINCIPAL : le seul sous-programme sans argument, et le dernier du fichier. C'est a cela que SolidWorks le reconnait.
' ===========================================================================================
Sub main()
    Dim i As Long, bons As Long, deja As Long, t As Double, ok As Boolean, non As String, titres(5) As String, racine As String
    Set swApp = Application.SldWorks
    Set Maths = swApp.GetMathUtility()
    PreparerDossier DOSSIER_SORTIE
    non = Empechement(IMPRIMEES)
    If non <> "" Then
        MsgBox non
        Exit Sub
    End If
    ReDim CompFichier(250)
    ReDim CompTeinte(250)
    ReDim CompPose(250, 11)
    ReDim CompObj(250)
    Pivots 5
    Examen = True
    Preferences True
    PreferencesAssemblage True
    Journal "=== " & Format(Now, "dd/mm/yyyy hh:mm") & " - SolidWorks " & swApp.RevisionNumber() & " - assemblage, macro version " & VERSION & " ==="
    t = Timer
    For i = 1 To NB_PIECES
        If Dir(Dossier & "\" & NomDePiece(i) & ".SLDPRT") <> "" And Not REFAIRE_ACHATS And InStr(A_REFAIRE, " " & NomDePiece(i) & " ") = 0 Then
            deja = deja + 1
        ElseIf ConstruirePiece(i) Then
            bons = bons + 1
        End If
    Next
    Journal "=== pieces achetees : " & bons & " construite(s) a l'identique, " & deja & " deja la, sur " & NB_PIECES & ", en " & Format((Timer - t) / 60, "0.0") & " min ==="
    ok = (bons + deja = NB_PIECES)
    i = InStrRev(Dossier, "\")
    racine = Left(Dossier, i)
    ImporterTrepied racine & "Trepied.step"
    For i = 1 To 5
        If Not ConstruireGroupe(i) Then ok = False
        If Not Doc Is Nothing Then titres(i) = Doc.GetTitle()
    Next
    If Not AssemblerTout(NomDeGroupe(6)) Then ok = False
    For i = 1 To 5
        If titres(i) <> "" Then swApp.CloseDoc titres(i)          ' leurs fenetres seulement : l'assemblage complet les garde
    Next
    PreferencesAssemblage False
    Preferences False
    Journal "        reglages : placer " & MemoPlacer & ", viser " & MemoViser & ", extrusions " & ListeMemo(31)
    Journal "=== " & IIf(ok, "assemblage complet, tout est a sa place et les deux axes tournent", "assemblage a revoir") & ", en " & Format((Timer - t) / 60, "0.0") & " min ==="
    Journal ""
    If ok Then
        MsgBox "L'assemblage est pret : " & NomDeGroupe(6) & Chr(13) & Chr(13) & "Attrape le panneau avec la souris : il s'incline, et la tete tourne sur le trepied." & Chr(13) & Chr(13) & Dossier
    Else
        MsgBox "L'assemblage est a revoir : le detail est dans Rapport_Assemblage.txt" & Chr(13) & Dossier
    End If
End Sub
