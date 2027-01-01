' ===========================================================================================
'  ETUDE_MOYEU : etude statique "poids et vent" du moyeu, dans SolidWorks Simulation.
'
'  A mettre a cote du dossier "Pieces SolidWorks". Il faut le module Simulation : dans SolidWorks,
'  Outils > Complements > SOLIDWORKS Simulation. Pour lancer : Outils > Macro > Executer.
'
'  Elle travaille sur une copie de Moyeu.SLDPRT, dans le dossier "Etude du moyeu" : la piece
'  d'origine ne change pas. Elle trace les deux bandes ou portent les roulements 6806, pose les
'  appuis, le poids et le vent, maille, calcule, puis compare avec le calcul fait par CalculiX.
'  Le resultat est dans Rapport_Etude.txt, avec des images. L'etude reste dans la piece : on peut
'  l'ouvrir et tout verifier a la main.
'
'  Ce fichier est ecrit par scripts/solidworks/etude_moyeu.py : ne pas le modifier a la main, sauf
'  la taille des elements. Il n'y a aucun accent, pour que SolidWorks le lise partout.
'
'  SolidWorks lance le dernier sous-programme sans argument : ce doit etre main, a la fin du
'  fichier. Tous les autres ont donc au moins un argument.
' ===========================================================================================
Option Explicit

'@REGLAGES@

Const DOSSIER_PIECES = "Pieces SolidWorks"
Const DOSSIER_ETUDE = "Etude du moyeu"
Const COPIE = "Moyeu_Etude"
Const NB_CAS = @NB_CAS@
Const MILLION As Double = 1000000

Dim swApp As Object, Doc As Object, Maths As Object
Dim Simu As Object, Etude As Object, Res As Object                ' SolidWorks Simulation : le module, l'etude en cours, ses resultats
Dim ChargePoids As Object, ChargeVent As Object
Dim Dossier As String, Racine As String
Dim NbErreurs As Long, NbRatees As Long
Dim FacesTenues As Variant, FacesChargees As Variant, FacesLibres As Variant
Dim CodeForce As Long, CodeLieu As Long, CodeLiaison As Long      ' numeros des unites et du type de liaison : essayes, puis verifies par le calcul
Dim Pas As Long, UPa As Long, UMm As Long
Dim Ecarte() As Boolean, NoeudMax As Long

' Un cas de vent : l'effort (N), et ce que CalculiX trouve (MPa et mm), avec un couplage distribue, puis avec une liaison rigide
Dim NomEtude As String, Vitesse As Double, Vent As Double
Dim RefVM As Double, RefCouches As Double, RefDepl As Double, RigideVM As Double, RigideCouches As Double, RigideDepl As Double

'@CAS@

' ===========================================================================================
'  RAPPORT
' ===========================================================================================
Private Sub Journal(ByVal texte As String)
    Dim n As Long
    On Error Resume Next
    n = FreeFile
    Open Dossier & "\Rapport_Etude.txt" For Append As #n
    Print #n, texte
    Close #n
End Sub

' Retient une erreur de SolidWorks sans arreter l'etude. Rend True s'il y en avait une. A appeler sous On Error Resume Next.
Private Function Signaler(ByVal quoi As String) As Boolean
    If Err.Number = 0 Then Exit Function
    Signaler = True
    NbErreurs = NbErreurs + 1
    If NbErreurs <= 40 Then Journal "        " & quoi & " : erreur " & Err.Number & ", " & Err.Description
    Err.Clear
End Function

Private Function Rater(ByVal texte As String) As Boolean
    NbRatees = NbRatees + 1
    Journal "ECART   " & texte
End Function

Private Function RacineCarree(ByVal a As Double) As Double
    Dim r As Double, i As Long
    If a <= 0 Then Exit Function
    r = IIf(a < 1, 1, a)
    For i = 1 To 80
        r = (r + a / r) / 2
    Next
    RacineCarree = r
End Function

' Un nombre rendu par SolidWorks : s'il arrive en texte ("1.5e+006"), Val le lit avec un point, quel que soit le reglage du PC.
Private Function Nb(ByVal v As Variant) As Double
    On Error Resume Next
    If VarType(v) = 8 Then Nb = Val(v) Else Nb = v
    Err.Clear
End Function

Private Function N2(ByVal x As Double) As String
    N2 = Format(x, "0.00")
End Function

Private Function N4(ByVal x As Double) As String
    N4 = Format(x, "0.0000")
End Function

' ===========================================================================================
'  PREPARATION : le dossier, la copie de la piece, et le module Simulation
' ===========================================================================================
' Rend ce qui empeche de commencer, ou rien.
Private Function Preparer(ByVal nom As String) As String
    Dim k As Long, n As Long, source As String, cible As String, ancien As String
    On Error Resume Next
    Racine = swApp.GetCurrentMacroPathName()
    k = InStrRev(Racine, "\")
    If k > 0 Then Racine = Left(Racine, k - 1) Else Racine = ""
    source = Racine & "\" & DOSSIER_PIECES & "\Moyeu.SLDPRT"
    If Dir(source) = "" Then source = Racine & "\Moyeu.SLDPRT"
    If Dir(source) = "" Then
        Preparer = "Moyeu.SLDPRT est introuvable." & Chr(13) & Chr(13) & "Cette macro doit etre a cote du dossier " & DOSSIER_PIECES & "."
        Exit Function
    End If
    Dossier = Racine & "\" & DOSSIER_ETUDE
    If Dir(Dossier, 16) = "" Then MkDir Dossier
    cible = Dossier & "\" & nom & ".SLDPRT"
    If Ouvert(source) Or Ouvert(cible) Then
        Preparer = "Ferme d'abord le moyeu dans SolidWorks (Fenetre > Fermer tout), puis recommence."
        Exit Function
    End If
    If Dir(cible) <> "" Then                                      ' l'etude d'avant est mise de cote, jamais ecrasee
        ancien = Dossier & "\Anciennes versions"
        If Dir(ancien, 16) = "" Then MkDir ancien
        For n = 1 To 9999
            If Dir(ancien & "\" & nom & " " & n & ".SLDPRT") = "" Then Exit For
        Next
        Name cible As ancien & "\" & nom & " " & n & ".SLDPRT"
    End If
    Err.Clear
    FileCopy source, cible
    If Err.Number <> 0 Or Dir(cible) = "" Then Preparer = "Impossible de copier Moyeu.SLDPRT dans " & Dossier & " : " & Err.Description
    Err.Clear
End Function

Private Function Ouvert(ByVal chemin As String) As Boolean
    Dim d As Object
    On Error Resume Next
    Set d = swApp.GetOpenDocumentByName(chemin)
    Ouvert = Not d Is Nothing
    Err.Clear
End Function

Private Function DossierSolidWorks(ByVal secours As String) As String
    Dim c As String
    On Error Resume Next
    c = swApp.GetExecutablePath()
    If LCase(Right(c, 4)) = ".exe" Then c = Left(c, InStrRev(c, "\") - 1)
    If Right(c, 1) = "\" Then c = Left(c, Len(c) - 1)
    If c = "" Then c = secours
    DossierSolidWorks = c
    Err.Clear
End Function

' Le module Simulation, s'il est charge. SolidWorks 2026 est la version 34, et son module Simulation la 19 : 15 de moins.
Private Function TrouverSimulation(ByVal dire As Boolean) As Object
    Dim noms As Variant, i As Long, o As Object, c As Object
    On Error Resume Next
    noms = Array("SldWorks.Simulation", "SldWorks.Simulation." & (Int(Val(swApp.RevisionNumber())) - 15), "CosmosWorks.CosmosWorks")
    For i = 0 To 2
        Set o = Nothing
        Set c = Nothing
        Set o = swApp.GetAddInObject(noms(i))
        If Not o Is Nothing Then Set c = o.CosmosWorks
        If Not c Is Nothing Then
            If dire Then Journal "        module Simulation : " & noms(i)
            Set TrouverSimulation = c
            Err.Clear
            Exit Function
        End If
    Next
    Err.Clear
End Function

Private Function ChargerSimulation(ByVal racineSW As String) As Boolean
    Dim chemins As Variant, i As Long, r As Long
    On Error Resume Next
    Set Simu = TrouverSimulation(True)
    If Simu Is Nothing Then
        chemins = Array(racineSW & "\Simulation\cosworks.dll", racineSW & "\cosworks.dll", racineSW & "\Simulation\sldsimulation.dll")
        For i = 0 To 2
            If Dir(chemins(i)) <> "" Then
                r = -99
                r = swApp.LoadAddIn(chemins(i))
                Signaler "LoadAddIn"
                Journal "        chargement de " & chemins(i) & " : reponse " & r
                Set Simu = TrouverSimulation(True)
                If Not Simu Is Nothing Then Exit For
            End If
        Next
    End If
    ChargerSimulation = Not Simu Is Nothing
    Err.Clear
End Function

' ===========================================================================================
'  LES FACES : deux bandes sur le tube, et le dessus de la bride
' ===========================================================================================
' Distance d'un point a une face (mm) ; -1 si SolidWorks ne repond pas.
Private Function Distance(ByVal face As Object, ByVal x As Double, ByVal y As Double, ByVal z As Double) As Double
    Dim q As Variant, dx As Double, dy As Double, dz As Double
    On Error Resume Next
    Distance = -1
    q = face.GetClosestPointOn(x / 1000, y / 1000, z / 1000)
    If IsArray(q) Then
        dx = q(0) * 1000 - x: dy = q(1) * 1000 - y: dz = q(2) * 1000 - z
        Distance = RacineCarree(dx * dx + dy * dy + dz * dz)
    End If
    Err.Clear
End Function

Private Function ToutesLesFaces(ByVal piece As Object) As Variant
    Dim corps As Variant
    On Error Resume Next
    corps = piece.GetBodies2(0, False)
    If IsArray(corps) Then ToutesLesFaces = corps(0).GetFaces()
    Signaler "GetFaces"
End Function

' La face du tube qui passe a la hauteur z (mm), ou rien.
Private Function FaceDuTube(ByVal z As Double) As Object
    Dim f As Variant, i As Long, b As Variant, d As Double
    On Error Resume Next
    f = ToutesLesFaces(Doc)
    If Not IsArray(f) Then Exit Function
    For i = 0 To UBound(f)
        b = Empty
        b = f(i).GetBox()
        d = -1
        If IsArray(b) Then
            If b(2) * 1000 < z + 0.1 And b(5) * 1000 > z - 0.1 And b(3) * 1000 < RAYON + 1 Then d = Distance(f(i), 0.6 * RAYON, 0.8 * RAYON, z)
        End If
        If d >= 0 And d < 0.001 Then
            Set FaceDuTube = f(i)
            Exit For
        End If
    Next
    Err.Clear
End Function

Private Function Aire(ByVal f As Object) As Double
    On Error Resume Next
    If Not f Is Nothing Then Aire = f.GetArea() * MILLION
    Err.Clear
End Function

' Un point du modele (mm), dans le repere de l'esquisse (m). Un tableau s'envoie entre doubles parentheses : sans elles, SolidWorks lit des zeros.
Private Function DansEsquisse(ByVal tr As Object, ByVal x As Double, ByVal y As Double, ByVal z As Double) As Variant
    Dim p(2) As Double, v As Variant, q As Object
    p(0) = x / 1000: p(1) = y / 1000: p(2) = z / 1000
    v = p
    Set q = Maths.CreatePoint((v))
    Set q = q.MultiplyTransform(tr)
    DansEsquisse = q.ArrayData
End Function

' Ligne de separation : un trait horizontal a la hauteur z, projete sur le tube. La forme ne change pas, mais la face est coupee en deux.
Private Function Separer(ByVal z As Double, ByVal nom As String) As Boolean
    Dim f As Object, plan As Object, m As Variant, tr As Object, a As Variant, b As Variant, n As Double, u As Double, face As Object, d As Object, avant As Double, essai As Long
    On Error Resume Next
    avant = Aire(FaceDuTube(z - 0.5))
    If Abs(Aire(FaceDuTube(z + 0.5)) - avant) > 0.1 Then          ' deja coupee
        Separer = True
        Exit Function
    End If
    Set f = Doc.FirstFeature()                                    ' un plan de base qui contient l'axe du tube (Z)
    Do While Not f Is Nothing
        If f.GetTypeName2() = "RefPlane" Then
            m = Empty
            m = f.GetSpecificFeature2().Transform.ArrayData
            If IsArray(m) Then
                If Abs(m(8)) < 0.001 And Abs(m(6)) + Abs(m(7)) > 0.999 Then
                    Set plan = f
                    Exit Do
                End If
            End If
        End If
        Set f = f.GetNextFeature()
    Loop
    Signaler "plans de base"
    If plan Is Nothing Then
        Rater "aucun plan de base ne contient l'axe du tube"
        Exit Function
    End If
    Doc.ClearSelection2 True
    plan.Select2 False, 0
    Doc.SketchManager.InsertSketch True
    Set tr = Doc.SketchManager.ActiveSketch.ModelToSketchTransform
    u = RAYON + 10
    a = DansEsquisse(tr, u, 0, z)                                 ' le trait suit X, ou Y si X sort du plan de l'esquisse
    n = IIf(Abs(a(2)) < 0.000001, 1, 0)
    a = DansEsquisse(tr, -u * n, -u * (1 - n), z)
    b = DansEsquisse(tr, u * n, u * (1 - n), z)
    Doc.SketchManager.AddToDB = True
    Doc.SketchManager.CreateLine a(0), a(1), 0, b(0), b(1), 0
    Doc.SketchManager.AddToDB = False
    Doc.SketchManager.InsertSketch True
    Signaler "esquisse de la separation"
    Set f = Doc.FeatureByPositionReverse(0)
    f.Name = "Trait " & nom
    Err.Clear
    For essai = 0 To 1
        Set face = FaceDuTube(z)
        Doc.ClearSelection2 True
        If essai = 0 Then
            f.Select2 False, 4
        Else
            f.Select2 False, 0          ' 4 : l'esquisse a projeter ; 1 : la face a couper
        End If
        Set d = Doc.SelectionManager.CreateSelectData()
        d.Mark = 1
        face.Select4 True, d
        Signaler "choix de la face"
        Doc.InsertSplitLineProject False, False
        Signaler "InsertSplitLineProject"
        Doc.ClearSelection2 True
        If Abs(Aire(FaceDuTube(z - 0.5)) - avant) > 0.1 Then
            Separer = True
            Set f = Doc.FeatureByPositionReverse(0)
            f.Name = "Separation " & nom
            Err.Clear
            Exit For
        End If
    Next
    If Not Separer Then Rater "la ligne de separation a " & z & " mm n'a pas coupe le tube"
End Function

' Range les faces : tenues (les deux bandes), chargees (le dessus de la bride), et toutes les autres.
Private Function RangerFaces(ByVal piece As Object) As Boolean
    Dim f As Variant, i As Long, b As Variant, h As Object, g As Object, k As Long, nc As Long, nl As Long, a1 As Double, a2 As Double, c() As Variant, l() As Variant, t(1) As Variant, x As Double
    Const PI2 = 6.28318530717959
    On Error Resume Next
    Set g = FaceDuTube((BAS + BANDE1) / 2)
    Set h = FaceDuTube((BANDE2 + EPAULEMENT) / 2)
    a1 = PI2 * RAYON * (BANDE1 - BAS)
    a2 = PI2 * RAYON * (EPAULEMENT - BANDE2)
    Journal "        bandes des roulements : " & N2(Aire(g)) & " et " & N2(Aire(h)) & " mm2 (attendu " & N2(a1) & " et " & N2(a2) & ")"
    If Abs(Aire(g) - a1) > 1 Or Abs(Aire(h) - a2) > 1 Then
        Rater "les deux bandes du tube n'ont pas la bonne taille"
        Exit Function
    End If
    Set t(0) = g
    Set t(1) = h
    FacesTenues = t
    f = ToutesLesFaces(piece)
    ReDim c(UBound(f))
    ReDim l(UBound(f))
    For i = 0 To UBound(f)
        b = Empty
        b = f(i).GetBox()
        k = 0
        If b(2) * 1000 > DESSUS - 0.05 Then k = 1
        x = (b(2) + b(5)) * 500                                   ' milieu, en hauteur
        If b(5) * 1000 - b(2) * 1000 > 1 And (x < BANDE1 Or (x > BANDE2 And x < EPAULEMENT)) Then
            If Abs(Distance(f(i), 0.6 * RAYON, 0.8 * RAYON, x)) < 0.001 Then k = 2
        End If
        If k = 1 Then
            Set c(nc) = f(i)
            nc = nc + 1
        ElseIf k = 0 Then
            Set l(nl) = f(i)
            nl = nl + 1
        End If
    Next
    Signaler "tri des faces"
    If nc = 0 Or nl = 0 Or nc + nl <> UBound(f) - 1 Then
        Rater "faces mal triees : " & nc & " dessus, " & nl & " libres, sur " & (UBound(f) + 1)
        Exit Function
    End If
    ReDim Preserve c(nc - 1)
    ReDim Preserve l(nl - 1)
    FacesChargees = c
    FacesLibres = l
    Journal "        faces : 2 tenues, " & nc & " chargees, " & nl & " libres"
    RangerFaces = True
End Function

' ===========================================================================================
'  L'ETUDE : matiere, appuis, charges, maillage
' ===========================================================================================
Private Function PoserMatiere(ByVal nom As String) As Boolean
    Dim corps As Object, m As Object, e As Long
    On Error Resume Next
    Set corps = Etude.SolidManager.GetComponentAt(0, e).GetSolidBodyAt(0, e)
    Signaler "GetSolidBodyAt"
    Set m = corps.GetDefaultMaterial()
    Signaler "GetDefaultMaterial"
    m.MaterialUnits = 0                                           ' unites du systeme international : Pa et kg/m3
    m.MaterialName = nom
    m.SetPropertyByName "EX", MODULE_E * MILLION, 0
    m.SetPropertyByName "NUXY", POISSON, 0
    m.SetPropertyByName "GXY", MODULE_E * MILLION / (2 + 2 * POISSON), 0
    m.SetPropertyByName "DENS", MASSE_VOL, 0
    m.SetPropertyByName "SIGXT", LIMITE * MILLION, 0
    m.SetPropertyByName "SIGYLD", LIMITE * MILLION, 0
    Signaler "SetPropertyByName"
    e = -99
    e = corps.SetSolidBodyMaterial(m)
    If Not Signaler("SetSolidBodyMaterial") Then PoserMatiere = (e = 0)
    If PoserMatiere Then
        Journal "OK      matiere : " & nom & ", module " & MODULE_E & " MPa, Poisson " & POISSON
    Else
        Rater "matiere refusee (code " & e & ")"
    End If
End Function

Private Function PoserAppuis(ByVal genre As Long) As Boolean
    Dim r As Object, e As Long
    On Error Resume Next
    Set r = Etude.LoadsAndRestraintsManager.AddRestraint(genre, (FacesTenues), Nothing, e)
    Signaler "AddRestraint"
    PoserAppuis = Not r Is Nothing
    If PoserAppuis Then
        Journal "OK      appuis : geometrie fixe sur les deux bandes des roulements"
    Else
        Rater "appuis refuses (code " & e & ")"
    End If
End Function

Private Function NouvelleCharge(ByVal nom As String, ByVal x As Double, ByVal y As Double, ByVal z As Double) As Object
    Dim c As Object, e As Long
    On Error Resume Next
    Set c = Etude.LoadsAndRestraintsManager.AddRemoteLoad(0, (FacesChargees), 0, x, y, z, e)
    Signaler "AddRemoteLoad"
    If c Is Nothing Then Rater "charge distante refusee : " & nom & " (code " & e & ")"
    Set NouvelleCharge = c
End Function

' Regle une charge distante : son point d'application (mm) et sa force (N), repartie sur tout le dessus sans le raidir (couplage distribue).
Private Function ReglerCharge(ByVal c As Object, ByVal nom As String, ByVal x As Double, ByVal y As Double, ByVal z As Double, ByVal fx As Double, ByVal fy As Double, ByVal fz As Double) As Boolean
    Dim e As Long, distribue As Boolean, pose As Boolean
    On Error Resume Next
    c.RemoteLoadBeginEdit
    Signaler "RemoteLoadBeginEdit"
    c.LocationUnit = CodeLieu                                     ' 0 : mm
    c.SetLocationValues x, y, z
    Signaler "SetLocationValues"
    distribue = c.AllowDistributedCoupling2()
    If Err.Number <> 0 Then
        Err.Clear
        distribue = c.AllowDistributedCoupling()
        If Err.Number <> 0 Then distribue = False
        Err.Clear
    End If
    If distribue Then
        c.ConnectionType = CodeLiaison
        c.WeightingFactor = 0
        c.ForceUnit = CodeForce
        c.TranslationUnit = 0
        Signaler "reglages du couplage"
        c.SetForceOrTranslationValuesEx2 -1, 1, fx, 1, fy, 1, fz  ' 1 : une force dans cette direction
        If Err.Number <> 0 Then
            Err.Clear
            c.SetForceOrTranslationValuesEx True, 1, fx, 1, fy, 1, fz
        End If
        pose = Not Signaler("SetForceOrTranslationValuesEx2")
    End If
    If Not pose Then
        c.ForceOrTranslationUnit = CodeForce
        Err.Clear
        c.SetForceOrTranslationValues2 -1, -1, fx, -1, fy, -1, fz
        If Err.Number <> 0 Then
            Err.Clear
            c.SetForceOrTranslationValues True, True, fx, True, fy, True, fz
        End If
        pose = Not Signaler("SetForceOrTranslationValues2")
    End If
    e = -99
    e = c.RemoteLoadEndEdit()
    Signaler "RemoteLoadEndEdit"
    ReglerCharge = pose And (e = 0 Or e = -99)
    If Not ReglerCharge Then Rater "charge distante mal reglee : " & nom & " (code " & e & ", couplage distribue : " & distribue & ")"
End Function

Private Function PoserCharges(ByVal premiere As Boolean) As Boolean
    If premiere Then
        Set ChargePoids = NouvelleCharge("poids", POIDS_X, POIDS_Y, DESSUS)
        Set ChargeVent = NouvelleCharge("vent", 0, 0, VENT_Z)
    End If
    If ChargePoids Is Nothing Or ChargeVent Is Nothing Then Exit Function
    If Not ReglerCharge(ChargePoids, "poids", POIDS_X, POIDS_Y, DESSUS, 0, 0, -POIDS) Then Exit Function
    PoserCharges = ReglerCharge(ChargeVent, "vent", 0, 0, VENT_Z, 0, -Vent, 0)
End Function

Private Function Mailler(ByVal taille As Double) As Boolean
    Dim m As Object, e As Long, genre As Long
    On Error Resume Next
    Set m = Etude.Mesh
    m.Quality = 1                                                 ' haute : tetraedres a 10 noeuds
    For genre = 1 To 0 Step -1                                    ' 1 : base sur la courbure ; 0 : standard
        m.MesherType = genre
        If genre = 1 Then
            m.MinElementsInCircle = 12
            m.GrowthRatio = 1.5
        End If
        Signaler "reglages du maillage"
        e = -99
        e = Etude.CreateMesh(0, taille, IIf(genre = 1, taille / 3, taille / 20))       ' en mm : plus grande taille, puis plus petite (ou tolerance)
        Signaler "CreateMesh"
        If e = 0 Then Exit For
        Journal "        maillage " & IIf(genre = 1, "base sur la courbure", "standard") & " refuse (code " & e & ")"
    Next
    Mailler = (e = 0)
    If Mailler Then
        Journal "OK      maillage de " & taille & " mm : " & m.NodeCount & " noeuds, " & m.ElementCount & " elements"
    Else
        Rater "maillage refuse"
    End If
    Err.Clear
End Function

Private Function Calculer(ByVal nom As String) As Boolean
    Dim e As Long, t As Double
    On Error Resume Next
    t = Timer
    e = -99
    e = Etude.RunAnalysis()
    Signaler "RunAnalysis"
    Set Res = Nothing
    Set Res = Etude.Results
    Signaler "Results"
    Calculer = (e = 0) And Not Res Is Nothing
    If Calculer Then
        Journal "OK      calcul fini en " & Format(Timer - t, "0") & " s"
    Else
        Rater "calcul refuse : " & nom & " (code " & e & ")"
    End If
End Function

' ===========================================================================================
'  LES RESULTATS
' ===========================================================================================
' Plus grande valeur d'une contrainte (9 : von Mises ; 2 : le long de Z) ou d'un deplacement (3 : total), dans une unite donnee par son numero.
Private Function Extreme(ByVal contrainte As Boolean, ByVal composante As Long, ByVal unite As Long) As Double
    Dim v As Variant, e As Long
    On Error Resume Next
    If contrainte Then
        v = Res.GetMinMaxStress(composante, 0, Pas, Nothing, unite, e)
    Else
        v = Res.GetMinMaxDisplacement(composante, Pas, Nothing, unite, e)
    End If
    If Err.Number <> 0 And unite = 0 And Pas = 1 Then Signaler IIf(contrainte, "GetMinMaxStress", "GetMinMaxDisplacement")
    Err.Clear
    If IsArray(v) Then
        If UBound(v) >= 3 Then Extreme = Nb(v(3))
    End If
    Err.Clear
End Function

' Quel numero d'unite donne des pascals, et lequel des millimetres ? Un pascal est un million de fois plus petit qu'un MPa, un millimetre mille fois plus petit
' qu'un metre : les rapports le disent, sans rien supposer.
Private Function TrouverUnites(ByVal dernier As Long) As Boolean
    Dim v(9) As Double, i As Long, j As Long, t As String, tour As Long
    For tour = 0 To 1
        For Pas = 1 To 0 Step -1                                  ' numero du pas de calcul : 1 pour une etude statique, 0 dans les vieilles versions
            For i = 0 To dernier
                v(i) = Extreme(tour = 0, IIf(tour = 0, 9, 3), i)
            Next
            If v(0) <> 0 Or v(1) <> 0 Or v(2) <> 0 Then Exit For
        Next
        If Pas < 0 Then
            Rater IIf(tour = 0, "contraintes", "deplacements") & " illisibles"
            Exit Function
        End If
        t = ""
        For i = 0 To dernier
            t = t & " " & Format(v(i), "0.000000E+00")
            For j = 0 To dernier
                If v(j) <> 0 Then
                    If tour = 0 And Abs(v(i) / v(j) / MILLION - 1) < 0.001 Then UPa = i
                    If tour = 1 And Abs(v(i) / v(j) / 1000 - 1) < 0.001 Then UMm = i
                End If
            Next
        Next
        Journal "        " & IIf(tour = 0, "contrainte", "deplacement") & " : maximum dans chaque unite :" & t
    Next
    TrouverUnites = (UPa >= 0 And UMm >= 0)
    If Not TrouverUnites Then Rater "unites non reconnues (contrainte " & UPa & ", deplacement " & UMm & ")"
End Function

' Ce que les appuis reprennent, compare a ce qu'on a pose : 1 si tout y est ; 0 si SolidWorks ne le dit pas.
Private Function Peser(ByVal vertical As Double, ByVal lateral As Double) As Double
    Dim a As Variant, b As Variant, e As Long, i As Long, r As Double, x As Double, y As Double, z As Double, t As String, s As String
    On Error Resume Next
    Res.GetReactionForcesAndMomentsWithSelections Pas, Nothing, 0, (FacesTenues), a, b, e
    Signaler "GetReactionForcesAndMomentsWithSelections"
    If Not IsArray(a) Then
        Journal "        reactions des appuis : non donnees (code " & e & ")"
        Exit Function
    End If
    For i = 0 To UBound(a)
        s = s & " " & Format(Nb(a(i)), "0.000")
    Next
    For i = 0 To UBound(a) - 3
        x = Nb(a(i)): y = Nb(a(i + 1)): z = Nb(a(i + 2))
        r = RacineCarree(x * x + y * y + z * z)
        If r > 0.001 And Abs(Nb(a(i + 3)) - r) < 0.01 * r Then    ' trois composantes, puis leur resultante
            r = r / RacineCarree(vertical * vertical + lateral * lateral)
            If Peser = 0 Or Abs(r - 1) < Abs(Peser - 1) Then
                Peser = r
                t = N2(x) & " ; " & N2(y) & " ; " & N2(z) & " N"
            End If
        End If
    Next
    Err.Clear
    If Peser = 0 Then
        Journal "        reactions des appuis illisibles :" & s
    Else
        Journal IIf(Abs(Peser - 1) < 0.02, "OK      ", "        ") & "les appuis reprennent " & t & " (pose : 0 ; " & N2(-lateral) & " ; " & N2(-vertical) & " N)"
    End If
End Function

' Une contrainte sur des faces : noeud, valeur, noeud, valeur...
Private Function Valeurs(ByVal composante As Long, ByVal faces As Variant) As Variant
    Dim e As Long, v As Variant
    On Error Resume Next
    v = Res.GetStressForEntities3(True, composante, Pas, Nothing, (faces), UPa, 0, 0, False, e)
    Signaler "GetStressForEntities3"
    If IsArray(v) Then Valeurs = v
End Function

' Les noeuds tenus ou charges ne comptent pas : la contrainte y depend surtout de la facon de tenir ou de pousser.
Private Function EcarterNoeuds(ByVal faces As Variant, ByVal premier As Boolean) As Boolean
    Dim v As Variant, i As Long, n As Long
    v = Valeurs(9, faces)
    If Not IsArray(v) Then Exit Function
    If premier Then
        NoeudMax = 0
        ReDim Ecarte(0)
    End If
    For i = 0 To UBound(v) - 1 Step 2
        If Nb(v(i)) > n Then n = Nb(v(i))
    Next
    If n > NoeudMax Then
        NoeudMax = n
        ReDim Preserve Ecarte(NoeudMax)
    End If
    For i = 0 To UBound(v) - 1 Step 2
        Ecarte(Nb(v(i))) = True
    Next
    EcarterNoeuds = True
End Function

' Plus grande contrainte (MPa) sur les faces libres. Le millieme le plus haut est ecarte (pointes du maillage), comme dans le calcul de reference.
Private Function Maximum(ByVal composante As Long) As Double
    Dim v As Variant, i As Long, j As Long, k As Long, n As Long, m As Long, x As Double, y As Double, vu() As Boolean, haut() As Double
    v = Valeurs(composante, FacesLibres)
    If Not IsArray(v) Then Exit Function
    For i = 0 To UBound(v) - 1 Step 2
        If Nb(v(i)) > m Then m = Nb(v(i))
    Next
    If m > NoeudMax Then
        NoeudMax = m
        ReDim Preserve Ecarte(NoeudMax)
    End If
    ReDim vu(NoeudMax)
    For i = 0 To UBound(v) - 1 Step 2
        j = Nb(v(i))
        If Not Ecarte(j) And Not vu(j) Then
            vu(j) = True
            n = n + 1
        End If
    Next
    k = Int(n / 1000)
    If k < 3 Then k = 3
    If n <= k Then Exit Function
    ReDim haut(k)
    For i = 0 To k
        haut(i) = -1E+30
    Next
    ReDim vu(NoeudMax)
    For i = 0 To UBound(v) - 1 Step 2
        j = Nb(v(i))
        If Not Ecarte(j) And Not vu(j) Then
            vu(j) = True
            x = Nb(v(i + 1))
            If x > haut(k) Then
                For m = 0 To k                                    ' les plus grandes, de la premiere a la derniere
                    If x > haut(m) Then
                        y = haut(m)
                        haut(m) = x
                        x = y
                    End If
                Next
            End If
        End If
    Next
    Maximum = haut(k) / MILLION
End Function

Private Function Comparer(ByVal quoi As String, ByVal trouve As Double, ByVal calculix As Double, ByVal unite As String, ByVal tolerance As Double) As Boolean
    Dim e As Double, t As String
    If calculix <> 0 Then e = trouve / calculix - 1
    Comparer = Abs(e) <= tolerance
    t = quoi & " : " & N4(trouve) & " " & unite & " (CalculiX : " & N4(calculix) & ", ecart " & Format(100 * e, "+0;-0;0") & " %)"
    If Comparer Then
        Journal "OK      " & t
    Else
        Rater t
    End If
End Function

' ===========================================================================================
'  IMAGES
' ===========================================================================================
Private Sub Photo(ByVal trace As Object, ByVal nom As String)
    Dim e As Long, w As Long, i As Long, c As String, propre As String
    On Error Resume Next
    trace.ActivatePlot
    Signaler "ActivatePlot"
    For i = 1 To Len(nom)
        c = Mid(nom, i, 1)
        If InStr("\/:*?<>|" & Chr(34), c) = 0 And Asc(c) > 31 Then propre = propre & c
    Next
    Doc.ShowNamedView2 "", 7
    Doc.ViewZoomtofit2
    Doc.Extension.SaveAs Dossier & "\" & NomEtude & " - " & propre & ".jpg", 0, 1, Nothing, e, w
    Signaler "image"
End Sub

' Les traces que SolidWorks fait de lui-meme a la fin du calcul (contraintes, deplacements, deformations).
Private Sub Photos(ByVal plafond As Long)
    Dim noms As Variant, i As Long, n As Long, p As Object, e As Long
    On Error Resume Next
    noms = Res.GetPlotNames()
    Signaler "GetPlotNames"
    If IsArray(noms) Then
        For i = UBound(noms) To 0 Step -1                         ' les contraintes en dernier : elles restent a l'ecran
            Set p = Nothing
            Set p = Res.GetPlot(noms(i), e)
            Signaler "GetPlot"
            If Not p Is Nothing And n < plafond Then
                Photo p, noms(i)
                n = n + 1
            End If
        Next
    End If
    If n = 0 Then
        Set p = Nothing
        Set p = Res.CreatePlot(0, 9, UPa, False, e)
        If p Is Nothing Then Set p = Res.CreatePlot(1, 9, UPa, False, e)
        Signaler "CreatePlot"
        If Not p Is Nothing Then Photo p, "contraintes"
    End If
    Err.Clear
End Sub

' ===========================================================================================
'  UN CAS DE VENT, DU DEBUT A LA FIN
' ===========================================================================================
Private Function Etudier(ByVal k As Long) As Boolean
    Dim e As Long, tour As Long, p As Double, q As Double, d As Double, vm As Double, co As Double, bascule As Long, avant As Double, ok As Boolean, ratees As Long
    On Error Resume Next
    Cas k
    ratees = NbRatees
    Journal ""
    Journal "--- " & NomEtude & " : poids " & N2(POIDS) & " N, vent " & N2(Vent) & " N ---"
    Set Etude = Nothing
    Set Etude = Simu.ActiveDoc.StudyManager.CreateNewStudy3(NomEtude, 0, 0, e)
    Signaler "CreateNewStudy3"
    If Etude Is Nothing Then
        Rater "etude refusee (code " & e & ") : le module Simulation est charge, mais ne cree pas d'etude. Sa licence est-elle active ?"
        Exit Function
    End If
    If Not PoserMatiere("PETG imprime") Then Exit Function
    If Not PoserAppuis(0) Then Exit Function
    If Not PoserCharges(True) Then Exit Function
    If Not Mailler(MAILLE) Then Exit Function
    ' Les numeros d'unite et de liaison sont ceux de la documentation. Le calcul les verifie : les appuis doivent reprendre la charge posee, et la bride bouger
    ' comme prevu. Sinon, on essaie les autres numeros.
    For tour = 1 To 12
        If Not Calculer(NomEtude) Then Exit Function
        If UPa < 0 Or UMm < 0 Then
            If Not TrouverUnites(5) Then Exit Function
        End If
        d = Extreme(False, 3, UMm)
        q = d / RefDepl                                           ' 1 : la bride bouge comme prevu
        p = Peser(POIDS, Vent)
        If p = 0 Then p = IIf(q > 3 Or q < 0.33, q, 1)            ' SolidWorks ne dit pas les reactions : on se fie au mouvement
        If Abs(p - 1) > 0.02 Then
            If CodeForce >= 3 Then Exit For
            CodeForce = CodeForce + 1
            Journal "        la charge n'est pas la bonne (" & N4(p) & " fois) : autre unite de force, numero " & CodeForce
        ElseIf Abs(q - 1) <= 0.25 Then
            Exit For
        ElseIf (q > 3 Or q < 0.2) And CodeLieu < 4 Then
            CodeLieu = CodeLieu + 1
            Journal "        la bride bouge " & N4(q) & " fois trop : autre unite de longueur, numero " & CodeLieu
        ElseIf bascule = 0 Then
            bascule = 1
            avant = Abs(q - 1)
            CodeLiaison = 1 - CodeLiaison
            Journal "        la bride bouge de " & N4(d) & " mm au lieu de " & N4(RefDepl) & " : autre type de liaison, numero " & CodeLiaison
        ElseIf bascule = 1 And Abs(q - 1) > avant Then
            bascule = 2
            CodeLiaison = 1 - CodeLiaison                         ' c'etait mieux avant
        Else
            Exit For
        End If
        If Not PoserCharges(False) Then Exit Function
    Next
    If Abs(p - 1) > 0.02 Then Rater "la charge posee n'est pas celle voulue (" & N4(p) & " fois)"
    If Abs(q - 1) > 0.25 And Abs(d / RigideDepl - 1) <= 0.25 Then
        Journal "        liaison rigide : le dessus de la bride reste plat. On compare au calcul de CalculiX fait de la meme facon"
        RefVM = RigideVM
        RefCouches = RigideCouches
        RefDepl = RigideDepl
    End If
    Comparer "deplacement maximal", d, RefDepl, "mm", 0.25
    ok = EcarterNoeuds(FacesTenues, True)
    If ok Then ok = EcarterNoeuds(FacesChargees, False)
    If ok Then
        vm = Maximum(9)
        co = Maximum(2)
        Comparer "contrainte de von Mises", vm, RefVM, "MPa", 0.25
        Comparer "traction en travers des couches", co, RefCouches, "MPa", 0.25
    Else
        vm = Extreme(True, 9, UPa) / MILLION                      ' plus severe : les appuis comptent aussi
        co = Extreme(True, 2, UPa) / MILLION
        If vm > 0.7 * RefVM And vm < 2.5 * RefVM And co > 0.7 * RefCouches And co < 2.5 * RefCouches Then
            Journal "OK      SolidWorks ne donne pas les contraintes face par face. Sur toute la piece, appuis compris : von Mises " & N2(vm) & " MPa, en travers des couches " & N2(co) & " MPa"
        Else
            Rater "contraintes, appuis compris : von Mises " & N2(vm) & " MPa, en travers des couches " & N2(co) & " MPa (CalculiX, sans les appuis : " & N2(RefVM) & " et " & N2(RefCouches) & ")"
        End If
    End If
    Journal "        von Mises maximal en comptant les appuis : " & N2(Extreme(True, 9, UPa) / MILLION) & " MPa"
    If vm > 0 And co > 0 Then
        d = LIMITE / vm
        If LIMITE_COUCHES / co < d Then d = LIMITE_COUCHES / co
        Journal IIf(d >= 2, "OK      ", "        ") & "coefficients de securite : " & Format(LIMITE / vm, "0.0") & " dans les couches, " & Format(LIMITE_COUCHES / co, "0.0") & " en travers" _
            & IIf(Vitesse = 5, " (le cahier des charges demande 2)", "")
    End If
    Photos 4
    Etudier = (NbRatees = ratees)
End Function

' En cas d'echec : la liste des commandes de ce module Simulation, fournie avec SolidWorks, a cote du rapport. Elle dit pourquoi une commande a ete refusee.
Private Sub JoindreDefinitions(ByVal racineSW As String)
    Dim c As Variant, i As Long
    On Error Resume Next
    c = Array(racineSW & "\api\redist\SolidWorks.Interop.cosworks.dll", racineSW & "\SolidWorks.Interop.cosworks.dll", racineSW & "\api\redist\CLR2\SolidWorks.Interop.cosworks.dll")
    For i = 0 To 2
        If Dir(c(i)) <> "" Then
            FileCopy c(i), Dossier & "\SolidWorks.Interop.cosworks.dll"
            Journal "        definitions jointes : " & c(i)
            Exit For
        End If
    Next
    Err.Clear
End Sub

' ===========================================================================================
'  PROGRAMME PRINCIPAL : le seul sous-programme sans argument, et le dernier du fichier. C'est a cela que SolidWorks le reconnait.
' ===========================================================================================
Sub main()
    Dim non As String, racineSW As String, k As Long, bons As Long, e As Long, w As Long, t As Double
    Set swApp = Application.SldWorks
    Set Maths = swApp.GetMathUtility()
    non = Preparer(COPIE)
    If non <> "" Then
        MsgBox non
        Exit Sub
    End If
    t = Timer
    CodeForce = 0
    CodeLieu = 0
    CodeLiaison = 1
    UPa = -1
    UMm = -1
    Journal "=== " & Format(Now, "dd/mm/yyyy hh:mm") & " - SolidWorks " & swApp.RevisionNumber() & " - etude du moyeu, macro version " & VERSION & " ==="
    racineSW = DossierSolidWorks("C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS")
    If Not ChargerSimulation(racineSW) Then
        Journal "ECART   le module SolidWorks Simulation n'est pas charge"
        Journal ""
        MsgBox "Le module Simulation n'est pas charge." & Chr(13) & Chr(13) & "Outils > Complements : coche SOLIDWORKS Simulation (case de gauche), puis OK, et relance cette macro." & Chr(13) & Chr(13) _
            & "S'il n'est pas dans la liste, il n'est pas installe avec ce SolidWorks."
        Exit Sub
    End If
    On Error Resume Next
    Set Doc = swApp.OpenDoc6(Dossier & "\" & COPIE & ".SLDPRT", 1, 1, "", e, w)
    Signaler "OpenDoc6"
    If Doc Is Nothing Then
        Rater "la copie du moyeu ne s'ouvre pas (code " & e & ")"
    Else
        swApp.ActivateDoc3 Doc.GetTitle(), False, 1, e
        Err.Clear
        If Separer(BANDE1, "roulement du bas") Then
            If Separer(BANDE2, "roulement du haut") Then
                If RangerFaces(Doc) Then
                    For k = 1 To NB_CAS
                        If Etudier(k) Then bons = bons + 1
                        If Etude Is Nothing Then Exit For
                    Next
                End If
            End If
        End If
        Doc.ClearSelection2 True
        If Not Doc.Save3(1, e, w) Then Rater "la piece avec son etude n'est pas enregistree (code " & e & ")"
        Signaler "Save3"
    End If
    If bons < NB_CAS Then JoindreDefinitions racineSW
    Journal ""
    Journal "        reglages : pas " & Pas & ", unites " & UPa & " et " & UMm & ", force " & CodeForce & ", lieu " & CodeLieu & ", liaison " & CodeLiaison
    Journal "=== " & IIf(bons = NB_CAS And NbRatees = 0, "etude reussie : SolidWorks et CalculiX trouvent la meme chose", "etude a revoir") & ", en " & Format((Timer - t) / 60, "0.0") & " min ==="
    Journal ""
    If bons = NB_CAS And NbRatees = 0 Then
        MsgBox "L'etude du moyeu est faite : SolidWorks et CalculiX trouvent la meme chose." & Chr(13) & Chr(13) & "Le rapport et les images sont dans :" & Chr(13) & Dossier
    Else
        MsgBox "L'etude est a revoir : le detail est dans Rapport_Etude.txt" & Chr(13) & Dossier
    End If
End Sub
