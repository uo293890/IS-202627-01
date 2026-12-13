package es.uniovi.converter

object Conversion {
    fun convert(text: String, factor: Double): Double? {
        val value = text.trim().replace(',', '.').toDoubleOrNull() ?: return null
        if (!value.isFinite() || value < 0 || !factor.isFinite() || factor <= 0) return null
        return (value * factor).takeIf { it.isFinite() }
    }
}
