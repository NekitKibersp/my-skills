// Заглушка windows.h для проверки сборки на Linux (g++ -Istub). В VS не нужна.
// SetConsoleTextAttribute печатает маркер \x1b[<attr>w — console_shot.py рисует по нему цвета.
#pragma once
#include <cstdio>
#include <cstdlib>
typedef unsigned long DWORD; typedef int BOOL; typedef void* HANDLE; typedef unsigned short WORD;
#define STD_OUTPUT_HANDLE ((DWORD)-11)
inline HANDLE GetStdHandle(DWORD) { return (HANDLE)1; }
inline BOOL SetConsoleCP(unsigned) { return 1; }
inline BOOL SetConsoleOutputCP(unsigned) { return 1; }
inline BOOL SetConsoleTextAttribute(HANDLE, WORD a) { fflush(stdout); printf("\x1b[%uw", (unsigned)a); fflush(stdout); return 1; }
inline void Sleep(DWORD) {}
