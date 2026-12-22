#pragma once
// Ce que le monde simulé offre aux deux cartes.
#include <cstddef>
#include <cstdint>
#include <ctime>
uint64_t mondeMicros(int carte);
void   mondeAttendre(int carte, uint64_t us);
void   mondeDormir(uint64_t us);
void   mondeMode(int carte, int broche, int mode);
void   mondeEcrire(int carte, int broche, int v);
int    mondeLire(int carte, int broche);
void   mondeChien(int carte, bool activer);
void   mondeEnvoyer(int carte, int port, const char *s, size_t n);
int    mondeRecu(int carte, int port, bool prendre);
bool   mondeUsb();
time_t mondeHeure();
void   mondeRegler(time_t utc);
void   mondeNtp();
bool   mondeWifi(int demande);                                           // 1 : allumer, 0 : éteindre, -1 : connecté ?
bool   mondeI2cEcrire(uint8_t adresse, const uint8_t *octets, size_t n);
bool   mondeI2cLire(uint8_t adresse, uint8_t *octets, size_t n);
int    mondeEmettre(const uint8_t *octets, size_t n);
void   mondeEcran(const char *lignes);
size_t mondeMemoire(const char *cle, void *valeur, size_t n, bool ecrire);
