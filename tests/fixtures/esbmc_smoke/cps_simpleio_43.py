# Conferência do ESBMC usada por scripts/atualizar_esbmc.sh, sem LLM.
# Função copiada sem mudança de dataset/disciplina_pgene601/funcao_com_bug/cps_simpleio_43.py;
# in_min == in_max dispara ZeroDivisionError. As linhas depois da função foram escritas à mão.
def map_range(x, in_min, in_max, out_min, out_max):
    """
    Maps a number from one range to another.
    Note: This implementation handles values < in_min differently than arduino's map function does.

    :return: Returns value mapped to new range
    :rtype: float
    """
    mapped = (x-in_min) * (out_max - out_min) / (in_max-in_min) + out_min
    if out_min <= out_max:
        return max(min(mapped, out_max), out_min)
    return min(max(mapped, out_max), out_min)


x: int = nondet_int()
in_min: int = nondet_int()
in_max: int = nondet_int()
__ESBMC_assume(0 <= x <= 10)
__ESBMC_assume(0 <= in_min <= in_max <= 10)
map_range(x, in_min, in_max, 0, 100)
