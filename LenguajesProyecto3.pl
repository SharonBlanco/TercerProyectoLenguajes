:- use_module(library(http/http_open)).
:- use_module(library(http/json)).
:- use_module(library(http/http_ssl_plugin)).
:- use_module(library(solution_sequences)).
:- use_module(library(lists)).

% ===========================
% ==== CONFIGURACIÓN ========
% ===========================
base("https://firestore.googleapis.com/v1/projects/test-e1f87/databases/(default)/documents").

url(Path, URL) :-
    base(Base),
    format(string(URL), "~w/~w", [Base, Path]).

% ===========================
% ==== HECHOS DINÁMICOS =====
% ===========================
:- dynamic postre/3.
:- dynamic entrada/3.
:- dynamic carne/2.
:- dynamic carbohidrato/2.
:- dynamic vegetal/2.

% elegibles (resultado de aplicar filtros)
:- dynamic postre_elegible/3.
:- dynamic entrada_elegible/3.
:- dynamic carne_elegible/2.
:- dynamic vegetal_elegible/2.
:- dynamic carbohidrato_elegible/2.

% comidas con feedback
:- dynamic comida_aprendida/12.
% comida_aprendida(Entrada, Carbo, Carne, Vegetal, Postre, TotalCal,
%                  ProhibidosIng, RequeridosIng, ConPostre, CarnePreferida, 
%                  Vegetarianismo, Feedback)

:- dynamic comida_rechazada/11.
% Para blacklist temporal de combos rechazados

% combinaciones persistidas
:- dynamic comida_completa/6.

% bandera para usar o no postre
:- dynamic usar_postre/1.

% reglas aprendidas dinámicamente para priorizar recomendaciones
:- dynamic regla_preferencia/3.

% ===========================
% ==== LECTURA FIRESTORE ====
% ===========================
leer_coleccion(NombreColeccion, Datos) :-
    url(NombreColeccion, URL),
    http_open(URL, Stream, []),
    json_read_dict(Stream, Dict),
    close(Stream),
    (   get_dict(documents, Dict, Docs)
    ->  maplist(extraer_campos, Docs, Datos)
    ;   Datos = []
    ).

extraer_campos(Doc, Campos) :-
    get_dict(fields, Doc, F),
    findall(K-V,
        (   get_dict(K, F, Sub),
            ( get_dict(stringValue, Sub, V) -> true
            ; get_dict(integerValue, Sub, S), atom_number(S, V)
            ; get_dict(booleanValue, Sub, V) -> true
            ; get_dict(arrayValue, Sub, A),
              get_dict(values, A, Arr),
              maplist(extraer_array, Arr, V)
            )
        ),
        Campos).

extraer_array(D, V) :-
    ( get_dict(stringValue, D, V)
    ; get_dict(integerValue, D, S), atom_number(S, V)
    ).

% ===========================
% ==== CARGA COLECCIONES ====
% ===========================
cargar_postres :-
    retractall(postre(_,_,_)),
    leer_coleccion("postres", Datos),
    forall(
        member(D, Datos),
        ( member(nombre-N, D),
          member(calorias-C, D),
          member(ingredientes-I, D),
          assertz(postre(N, C, I))
        )
    ),
    length(Datos, N),
    format("Se cargaron ~w postres.~n", [N]).

cargar_entradas :-
    retractall(entrada(_,_,_)),
    leer_coleccion("entradas", Datos),
    forall(
        member(D, Datos),
        ( member(nombre-N, D),
          member(calorias-C, D),
          member(ingredientes-I, D),
          assertz(entrada(N, C, I))
        )
    ),
    length(Datos, N),
    format("Se cargaron ~w entradas.~n", [N]).

cargar_carnes :-
    retractall(carne(_,_)),
    leer_coleccion("carnes", Datos),
    forall(
        member(D, Datos),
        ( member(nombre-N, D),
          member(calorias-C, D),
          assertz(carne(N, C))
        )
    ),
    length(Datos, N),
    format("Se cargaron ~w carnes.~n", [N]).

cargar_carbohidratos :-
    retractall(carbohidrato(_,_)),
    leer_coleccion("carbohidratos", Datos),
    forall(
        member(D, Datos),
        ( member(nombre-N, D),
          member(calorias-C, D),
          assertz(carbohidrato(N, C))
        )
    ),
    length(Datos, N),
    format("Se cargaron ~w carbohidratos.~n", [N]).

cargar_vegetales :-
    retractall(vegetal(_,_)),
    leer_coleccion("vegetales", Datos),
    forall(
        member(D, Datos),
        ( member(nombre-N, D),
          member(calorias-C, D),
          assertz(vegetal(N, C))
        )
    ),
    length(Datos, N),
    format("Se cargaron ~w vegetales.~n", [N]).

cargar_todo :-
    cargar_postres,
    cargar_entradas,
    cargar_carnes,
    cargar_carbohidratos,
    cargar_vegetales,
    writeln("¡Todos los datos se cargaron correctamente desde Firestore!").

% ===========================
% ==== UTILIDADES LISTAS ====
% ===========================
hay_interseccion(A, B) :-
    member(X, A),
    memberchk(X, B), !.

disjuntas(A, B) :-
    \+ hay_interseccion(A, B).

incluye_todos([], _).
incluye_todos([X|Xs], Lista) :-
    memberchk(X, Lista),
    incluye_todos(Xs, Lista).

% ===========================
% ==== FILTROS ELEGIBLES ====
% ===========================
guardar_postres_sin(true, Prohibidos) :-
    retractall(postre_elegible(_,_,_)),
    forall(
        ( postre(N, C, Ing), disjuntas(Ing, Prohibidos) ),
        assertz(postre_elegible(N, C, Ing))
    ).
guardar_postres_sin(false, _) :-
    retractall(postre_elegible(_,_,_)).

guardar_entradas(ProhibidosIngredientes, RequeridosIngredientes) :-
    retractall(entrada_elegible(_,_,_)),
    forall(
        ( entrada(N, C, Ing),
          disjuntas(Ing, ProhibidosIngredientes),
          incluye_todos(RequeridosIngredientes, Ing)
        ),
        assertz(entrada_elegible(N, C, Ing))
    ).

guardar_carne(none, ProhibidosNombres, true) :-
    retractall(carne_elegible(_,_)),!.
guardar_carne(none, _ProhibidosNombres, false) :-
    retractall(carne_elegible(_,_)),
    forall(
        carne(N, C),
        assertz(carne_elegible(N, C))
    ), !.
guardar_carne(Nombre, _ProhibidosNombres, false) :-
    ( carne(Nombre, Cal) ->
        retractall(carne_elegible(_,_)),
        assertz(carne_elegible(Nombre, Cal))
    ;   format("No existe la carne '~w'. Usando todas las carnes.~n", [Nombre]),
        retractall(carne_elegible(_,_)),
        forall(
            carne(N, C),
            assertz(carne_elegible(N, C))
        )
    ),!.
guardar_carne(_, _ProhibidosNombres, true) :-
    retractall(carne_elegible(_,_)).

guardar_vegetales_sin(ProhibidosNombres) :-
    retractall(vegetal_elegible(_,_)),
    forall(
        ( vegetal(N, C), \+ memberchk(N, ProhibidosNombres) ),
        assertz(vegetal_elegible(N, C))
    ).

guardar_carbohidratos_sin(ProhibidosNombres) :-
    retractall(carbohidrato_elegible(_,_)),
    forall(
        ( carbohidrato(N, C), \+ memberchk(N, ProhibidosNombres) ),
        assertz(carbohidrato_elegible(N, C))
    ).

% ===========================
% ==== COMBINACIONES DIVERSAS ====
% ===========================
combo_valida(Min, Max, Entrada, Carbo, Carne, Vegetal, Postre, Total) :-
    entrada_elegible(Entrada, CalE, _),
    carbohidrato_elegible(Carbo, CalC),
    vegetal_elegible(Vegetal, CalV),
    (   carne_elegible(Carne, CalK)
    ->  true
    ;   Carne = none, CalK = 0
    ),
    (   usar_postre(true)
    ->  postre_elegible(Postre, CalP, _)
    ;   Postre = none, CalP = 0
    ),
    Total is CalE + CalC + CalK + CalV + CalP,
    Total >= Min, Total =< Max,
    % NO debe estar en la lista de rechazados
    \+ comida_rechazada(Entrada, Carbo, Carne, Vegetal, Postre, _, _, _, _, _, _).

% Verifica que un combo sea diverso (al menos 2 de 4 componentes deben ser diferentes)
combo_suficientemente_diverso(combo(E, Cb, Cn, V, _, _), Usados) :-
    findall(E0, member(combo(E0, _, _, _, _, _), Usados), EntradasUsadas),
    findall(Cb0, member(combo(_, Cb0, _, _, _, _), Usados), CarbosUsados),
    findall(Cn0, member(combo(_, _, Cn0, _, _, _), Usados), CarnesUsadas),
    findall(V0, member(combo(_, _, _, V0, _, _), Usados), VegetalesUsados),
    
    (   \+ memberchk(E, EntradasUsadas) -> EntradaNueva = 1 ; EntradaNueva = 0 ),
    (   \+ memberchk(Cb, CarbosUsados) -> CarboNuevo = 1 ; CarboNuevo = 0 ),
    (   \+ memberchk(Cn, CarnesUsadas) -> CarneNueva = 1 ; CarneNueva = 0 ),
    (   \+ memberchk(V, VegetalesUsados) -> VegetalNuevo = 1 ; VegetalNuevo = 0 ),
    
    Diferentes is EntradaNueva + CarboNuevo + CarneNueva + VegetalNuevo,
    Diferentes >= 2.

seleccionar_n_diversos(0, _, Acc, Acc) :- !.
seleccionar_n_diversos(_, [], Acc, Acc) :- !.
seleccionar_n_diversos(N, [Combo|Resto], Acc, Resultado) :-
    N > 0,
    (   combo_suficientemente_diverso(Combo, Acc)
    ->  N1 is N - 1,
        seleccionar_n_diversos(N1, Resto, [Combo|Acc], Resultado)
    ;   seleccionar_n_diversos(N, Resto, Acc, Resultado)
    ).

% ===========================
% ==== APRENDIZAJE SIMBÓLICO ====
% ===========================

aprender_preferencias :-
    retractall(regla_preferencia(_,_,_)),
    findall((E, Cb, Cn, V, P),
            comida_aprendida(E, Cb, Cn, V, P, _, _, _, _, _, _, aceptado),
            Menus),
    length(Menus, Total),
    (   Total =:= 0
    ->  true
    ;   generar_reglas_componentes(Menus, Total),
        contar_reglas_preferencia(NumReglas),
        (   NumReglas > 0
        ->  format("Reglas de preferencia activas: ~w~n", [NumReglas])
        ;   writeln("Sin reglas de preferencia activas.")
        )
    ).

contar_reglas_preferencia(Num) :-
    findall(1, regla_preferencia(_,_,_), Lista),
    length(Lista, Num).

generar_reglas_componentes(Menus, Total) :-
    generar_reglas_para_tipo(entrada, Menus, Total),
    generar_reglas_para_tipo(carbohidrato, Menus, Total),
    generar_reglas_para_tipo(carne, Menus, Total),
    generar_reglas_para_tipo(vegetal, Menus, Total),
    generar_reglas_para_tipo(postre, Menus, Total).

generar_reglas_para_tipo(Tipo, Menus, Total) :-
    findall(Valor,
        ( member((E, Cb, Cn, V, P), Menus),
          valor_por_tipo(Tipo, E, Cb, Cn, V, P, Valor)
        ), Valores),
    Valores \= [],
    contar_frecuencias(Valores, Conteos),
    predsort(comparar_conteos, Conteos, ConteosOrdenados),
    tomar_primeros(3, ConteosOrdenados, Relevantes),
    calcular_umbral(Total, Umbral),
    forall(
        ( member(Valor-Count, Relevantes),
          Count >= Umbral
        ),
        ( Score is Count / Total,
          assertz(regla_preferencia(Tipo, Valor, Score))
        )
    ).

valor_por_tipo(entrada, Entrada, _, _, _, _, Entrada).
valor_por_tipo(carbohidrato, _, Carbo, _, _, _, Carbo).
valor_por_tipo(carne, _, _, Carne, _, _, Carne).
valor_por_tipo(vegetal, _, _, _, Vegetal, _, Vegetal).
valor_por_tipo(postre, _, _, _, _, Postre, Postre).

calcular_umbral(Total, Umbral) :-
    (   Total >= 3
    ->  Porcentaje is ceiling(Total * 0.35),
        Umbral is max(2, Porcentaje)
    ;   Umbral = 1
    ).

comparar_conteos(Delta, _Valor1-Count1, _Valor2-Count2) :-
    compare(Delta, Count2, Count1).

tomar_primeros(_, [], []).
tomar_primeros(0, _, []) :- !.
tomar_primeros(N, [H|T], [H|Rest]) :-
    N > 0,
    N1 is N - 1,
    tomar_primeros(N1, T, Rest).

contar_frecuencias([], []).
contar_frecuencias(Lista, Conteos) :-
    msort(Lista, Ordenada),
    agrupar_conteos(Ordenada, Conteos).

agrupar_conteos([], []).
agrupar_conteos([H|T], [H-Count|Rest]) :-
    cuenta_iguales(H, T, RestoLista, CountRest),
    Count is CountRest + 1,
    agrupar_conteos(RestoLista, Rest).

cuenta_iguales(_, [], [], 0).
cuenta_iguales(H, [H|T], Resto, Count) :-
    cuenta_iguales(H, T, Resto, CountRest),
    Count is CountRest + 1.
cuenta_iguales(H, [X|T], [X|T], 0) :-
    H \= X.

puntaje_combo(E, Cb, Cn, V, P, Score) :-
    findall(S,
        ( regla_preferencia(entrada, E, S)
        ; regla_preferencia(carbohidrato, Cb, S)
        ; regla_preferencia(carne, Cn, S)
        ; regla_preferencia(vegetal, V, S)
        ; regla_preferencia(postre, P, S)
        ), Valores),
    sum_list(Valores, BaseScore),
    length(Valores, Coincidencias),
    Bonus is Coincidencias * 0.05,
    Score is BaseScore + Bonus.

anotar_score_combo(combo(E, Cb, Cn, V, P, T), score(Score, combo(E, Cb, Cn, V, P, T))) :-
    puntaje_combo(E, Cb, Cn, V, P, Score0),
    (   number(Score0)
    ->  Score = Score0
    ;   Score = 0
    ).

comparar_puntaje(Delta, score(S1, combo(_, _, _, _, _, T1)), score(S2, combo(_, _, _, _, _, T2))) :-
    compare(CmpScore, S2, S1),
    (   CmpScore = '='
    ->  compare(Delta, T1, T2)
    ;   Delta = CmpScore
    ).

extraer_combo(score(_, Combo), Combo).

elegir_comidas_top4(Min, Max, Top4) :-
    findall(combo(E, Cb, Cn, V, P, T),
            combo_valida(Min, Max, E, Cb, Cn, V, P, T),
            TodasCombos),

    length(TodasCombos, TotalCombos),
    format("Total de combinaciones generadas: ~w~n", [TotalCombos]),

    (   TotalCombos > 0
    ->  maplist(anotar_score_combo, TodasCombos, ConScore),
        predsort(comparar_puntaje, ConScore, OrdenadosScore),
        maplist(extraer_combo, OrdenadosScore, CombosOrdenados),
        seleccionar_n_diversos(4, CombosOrdenados, [], Top4Inversa),
        reverse(Top4Inversa, Top4),
        length(Top4, NumSeleccionadas),
        (   NumSeleccionadas > 0
        ->  format("Se seleccionaron ~w combinaciones diversas~n", [NumSeleccionadas])
        ;   writeln("No se pudieron seleccionar combinaciones diversas"),
            fail
        )
    ;   writeln("ERROR: No se generaron combinaciones válidas"),
        Top4 = [],
        fail
    ), !.

persistir_top4(Min, Max) :-
    retractall(comida_completa(_,_,_,_,_,_)),
    elegir_comidas_top4(Min, Max, Combos),
    length(Combos, NCombos),
    (   NCombos >= 1
    ->  forall(member(combo(E, Cb, Cn, V, P, T), Combos),
               assertz(comida_completa(E, Cb, Cn, V, P, T))),
        format("✓ Se persistieron ~w combinaciones diversas.~n", [NCombos])
    ;   writeln("ERROR: No se generaron combinaciones."),
        writeln("Sugerencia: Revisa tus filtros, pueden ser muy restrictivos."),
        fail
    ), !.

persistir_top4(_, _) :-
    writeln("No se pudieron generar combinaciones."),
    fail.

% ===========================
% ==== FEEDBACK DEL USUARIO ====
% ===========================

% Guardar comida con feedback en Firebase
guardar_comida_con_feedback(Entrada, Carbo, Carne, Vegetal, Postre, TotalCal, 
                            ProhibidosIng, RequeridosIng, ConPostre, 
                            CarnePreferida, Vegetarianismo, Feedback) :-
    url("comidaCompleta", URLBase),
    
    format(string(ProhibidosStr), '~w', [ProhibidosIng]),
    format(string(RequeridosStr), '~w', [RequeridosIng]),
    
    get_time(Timestamp),
    TimestampInt is floor(Timestamp),
    
    format(string(Body), 
        '{"fields": {
            "entrada": {"stringValue": "~w"},
            "carbohidrato": {"stringValue": "~w"},
            "carne": {"stringValue": "~w"},
            "vegetal": {"stringValue": "~w"},
            "postre": {"stringValue": "~w"},
            "totalCalorias": {"integerValue": "~w"},
            "prohibidosIngredientes": {"stringValue": "~w"},
            "requeridosIngredientes": {"stringValue": "~w"},
            "conPostre": {"booleanValue": ~w},
            "carnePreferida": {"stringValue": "~w"},
            "vegetarianismo": {"booleanValue": ~w},
            "feedback": {"stringValue": "~w"},
            "timestamp": {"integerValue": "~w"}
        }}',
        [Entrada, Carbo, Carne, Vegetal, Postre, TotalCal, 
         ProhibidosStr, RequeridosStr, ConPostre, CarnePreferida, 
         Vegetarianismo, Feedback, TimestampInt]),
    
    http_open(URLBase, Stream, [
        method(post),
        header('Content-Type', 'application/json'),
        post(atom(Body))
    ]),
    json_read_dict(Stream, Response),
    close(Stream),
    
    (   get_dict(name, Response, _)
    ->  format("Comida guardada con feedback '~w'~n", [Feedback])
    ;   writeln("Error al guardar en Firebase")
    ).

% Registrar cuando el usuario ACEPTA un menú
aceptar_menu(Entrada, Carbo, Carne, Vegetal, Postre, TotalCal, 
             ProhibidosIng, RequeridosIng, ConPostre, CarnePreferida, Vegetarianismo) :-
    guardar_comida_con_feedback(Entrada, Carbo, Carne, Vegetal, Postre, TotalCal,
                                ProhibidosIng, RequeridosIng, ConPostre, 
                                CarnePreferida, Vegetarianismo, aceptado),
    writeln("✓ Menú ACEPTADO y guardado para mejorar futuras recomendaciones").

% Registrar cuando el usuario RECHAZA un menú
rechazar_menu(Entrada, Carbo, Carne, Vegetal, Postre, TotalCal,
              ProhibidosIng, RequeridosIng, ConPostre, CarnePreferida, Vegetarianismo) :-
    % Guardar en Firebase
    guardar_comida_con_feedback(Entrada, Carbo, Carne, Vegetal, Postre, TotalCal,
                                ProhibidosIng, RequeridosIng, ConPostre,
                                CarnePreferida, Vegetarianismo, rechazado),
    % Guardar temporalmente en memoria para evitarlo en esta sesión
    assertz(comida_rechazada(Entrada, Carbo, Carne, Vegetal, Postre, TotalCal,
                            ProhibidosIng, RequeridosIng, ConPostre, 
                            CarnePreferida, Vegetarianismo)),
    writeln("✗ Menú RECHAZADO, evitaremos combinaciones similares").

% ===========================
% ==== CARGAR CON FEEDBACK (VERSIÓN SIMPLIFICADA) ====
% ===========================
cargar_comidas_por_feedback(MaxCal, MinCal, ProhibidosIng, RequeridosIng,
                           ConPostre, CarnePreferida, Vegetarianismo, Feedback) :-
    retractall(comida_aprendida(_,_,_,_,_,_,_,_,_,_,_,_)),
    leer_coleccion("comidaCompleta", Datos),
    
    % Convertir Feedback a string para comparar
    atom_string(Feedback, FeedbackStr),
    atom_string(CarnePreferida, CarnePrefStr),
    format(string(ProhibidosStr), '~w', [ProhibidosIng]),
    format(string(RequeridosStr), '~w', [RequeridosIng]),
    
    findall(
        comida(E, Cb, Cn, V, P, T),
        (   member(D, Datos),
            member(entrada-E, D),
            member(carbohidrato-Cb, D),
            member(carne-Cn, D),
            member(vegetal-V, D),
            member(postre-P, D),
            member(totalCalorias-T, D),
            member(feedback-F, D),
            (member(prohibidosIngredientes-ProhDB, D) -> true ; ProhDB = "[]"),
            (member(requeridosIngredientes-ReqDB, D) -> true ; ReqDB = "[]"),
            (member(conPostre-PostreDB, D) -> true ; PostreDB = true),
            (member(carnePreferida-CarneDB, D) -> true ; CarneDB = "none"),
            (member(vegetarianismo-VegDB, D) -> true ; VegDB = false),
            
            % COMPARAR COMO STRINGS
            F = FeedbackStr,
            ProhDB = ProhibidosStr,
            ReqDB = RequeridosStr,
            PostreDB = ConPostre,
            CarneDB = CarnePrefStr,
            VegDB = Vegetarianismo,
            T >= MinCal,
            T =< MaxCal
        ),
        Comidas
    ),
    
    length(Comidas, NumEncontradas),
    format("Menús con feedback '~w' encontrados: ~w~n", [Feedback, NumEncontradas]),
    
    forall(
        member(comida(E, Cb, Cn, V, P, T), Comidas),
        assertz(comida_aprendida(E, Cb, Cn, V, P, T, ProhibidosIng, 
                                RequeridosIng, ConPostre, CarnePreferida, 
                                Vegetarianismo, Feedback))
    ).
% ===========================
% ==== CARGAR RECHAZADAS (CORREGIDO) ====
% ===========================
cargar_comidas_rechazadas(ProhibidosIng, RequeridosIng, ConPostre, 
                         CarnePreferida, Vegetarianismo) :-
    retractall(comida_rechazada(_,_,_,_,_,_,_,_,_,_,_)),
    leer_coleccion("comidaCompleta", Datos),
    
    format(string(ProhibidosStr), '~w', [ProhibidosIng]),
    format(string(RequeridosStr), '~w', [RequeridosIng]),
    
    findall(
        comida(E, Cb, Cn, V, P, T),
        (   member(D, Datos),
            member(entrada-E, D),
            member(carbohidrato-Cb, D),
            member(carne-Cn, D),
            member(vegetal-V, D),
            member(postre-P, D),
            member(totalCalorias-T, D),
            member(feedback-F, D),
            member(prohibidosIngredientes-ProhibidosDB, D),
            member(requeridosIngredientes-RequeridosDB, D),
            member(conPostre-ConPostreDB, D),
            member(carnePreferida-CarneDB, D),
            member(vegetarianismo-VegetarismooDB, D),
            ProhibidosDB = ProhibidosStr,
            RequeridosDB = RequeridosStr,
            ConPostreDB = ConPostre,
            CarneDB = CarnePreferida,
            VegetarismooDB = Vegetarianismo,
            F = rechazado
        ),
        Rechazadas
    ),
    
    forall(
        member(comida(E, Cb, Cn, V, P, T), Rechazadas),
        assertz(comida_rechazada(E, Cb, Cn, V, P, T, ProhibidosIng, 
                                RequeridosIng, ConPostre, CarnePreferida, 
                                Vegetarianismo))
    ).

% ===========================
% ==== OBTENER COMIDAS INTELIGENTE ====
% ===========================

% Sistema inteligente: prioriza aceptados, evita rechazados, genera nuevos si es necesario
obtener_comidas_con_aprendizaje(MaxCal, MinCal, ProhibidosIng, RequeridosIng, 
                                ConPostre, CarnePreferida, Vegetarianismo) :-
    writeln(""),
    writeln("=== SISTEMA DE APRENDIZAJE ACTIVADO ==="),
    
    % 1) Cargar rechazados para blacklist
    cargar_comidas_rechazadas(ProhibidosIng, RequeridosIng, ConPostre, 
                             CarnePreferida, Vegetarianismo),
    findall(1, comida_rechazada(_,_,_,_,_,_,_,_,_,_,_), ListaRech),
    length(ListaRech, NumRech),
    format("Combos rechazados cargados: ~w~n", [NumRech]),

    % 2) Buscar menús ACEPTADOS con estos filtros
    cargar_comidas_por_feedback(MaxCal, MinCal, ProhibidosIng, RequeridosIng,
                                ConPostre, CarnePreferida, Vegetarianismo, aceptado),
    aprender_preferencias,

    findall(1, comida_aprendida(_,_,_,_,_,_,_,_,_,_,_,aceptado), Aceptadas),
    length(Aceptadas, NumAceptadas),
    format("Menús aceptados encontrados: ~w~n", [NumAceptadas]),
    
    (   NumAceptadas >= 1
    ->  % Hay menús aceptados, priorizarlos
        writeln("✓ Priorizando menús que te han gustado..."),
        retractall(comida_completa(_,_,_,_,_,_)),
        % Tomar hasta 4 menús aceptados
        findnsols(4, 
                 (E, Cb, Cn, V, P, T),
                 comida_aprendida(E, Cb, Cn, V, P, T, _, _, _, _, _, aceptado),
                 Menús),
        forall(
            member((E, Cb, Cn, V, P, T), Menús),
            assertz(comida_completa(E, Cb, Cn, V, P, T))
        ),
        length(Menús, NumCargados),
        format("Se cargaron ~w menús de tu historial~n", [NumCargados])
    ;   % No hay suficientes aceptados, generar nuevos evitando rechazados
        writeln("Generando menús nuevos (evitando rechazados)..."),
        inicializar_comida(MaxCal, MinCal, ProhibidosIng, 
                          RequeridosIng, ConPostre, 
                          CarnePreferida, Vegetarianismo)
    ),
    
    writeln(""),
    writeln("— Menús sugeridos —"),
    mostrar_comidas.

% ===========================
% ==== ORQUESTADOR ==========
% ===========================
inicializar_comida(MaxCal, MinCal, ProhibidosIng, RequeridosIng, ConPostre, CarnePreferida, Vegetarianismo) :-
    cargar_todo,
    retractall(usar_postre(_)),
    assertz(usar_postre(ConPostre)),
    guardar_postres_sin(ConPostre, ProhibidosIng),
    guardar_entradas(ProhibidosIng, RequeridosIng),
    guardar_carbohidratos_sin(ProhibidosIng),
    guardar_vegetales_sin(ProhibidosIng),
    guardar_carne(CarnePreferida, [], Vegetarianismo),
    persistir_top4(MinCal, MaxCal).

% ===========================
% ==== MOSTRAR ==============
% ===========================
mostrar_postres_elegibles :-
    forall(
        postre_elegible(N, C, _),
        format("~w (~d kcal)~n", [N, C])
    ).

mostrar_entradas_elegibles :-
    forall(
        entrada_elegible(N, C, _),
        format("~w (~d kcal)~n", [N, C])
    ).

mostrar_carne_elegible :-
    forall(
        carne_elegible(N, C),
        format("~w (~d kcal)~n", [N, C])
    ).

mostrar_carbohidratos_elegibles :-
    forall(
        carbohidrato_elegible(N, C),
        format("~w (~d kcal)~n", [N, C])
    ).

mostrar_vegetales_elegibles :-
    forall(
        vegetal_elegible(N, C),
        format("~w (~d kcal)~n", [N, C])
    ).

mostrar_comidas :-
    findall((E, Cb, Cn, V, P, T), comida_completa(E, Cb, Cn, V, P, T), Comidas),
    length(Comidas, N),
    (   N > 0
    ->  forall(
          comida_completa(E, Cb, Cn, V, P, T),
          format("Entrada: ~w | Carbo: ~w | Carne: ~w | Veg: ~w | Postre: ~w | Total: ~d kcal~n",
                 [E, Cb, Cn, V, P, T])
        )
    ;   writeln("No hay comidas disponibles")
    ).
