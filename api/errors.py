"""Every failure the API can answer with: one exception = one HTTP status + one text code (tests/README.md, error table)"""


class ApiError(Exception):
    status = 400
    code = "api_error"
    message = "Algo salió mal"

    def __init__(self, message: str = "", **extra):
        super().__init__(message or self.message)
        self.extra = extra

    def to_json(self) -> dict:
        return {"error": self.code, "message": str(self), **self.extra}


class InvalidPinFormat(ApiError):
    status, code, message = 400, "invalid_pin_format", "El PIN son 4 números"


class StoreNotFound(ApiError):
    status, code, message = 404, "store_not_found", "Esa tienda no existe"


class WrongPin(ApiError):
    status, code, message = 401, "wrong_pin", "PIN incorrecto"


class StoreLocked(ApiError):
    status, code, message = 423, "store_locked", "Demasiados intentos"


class PinExpired(ApiError):
    status, code, message = 401, "pin_expired", "Ese PIN ya venció. Pide el de hoy al administrador"


class MissingToken(ApiError):
    status, code, message = 401, "missing_token", "Inicia sesión para continuar"


class InvalidToken(ApiError):
    status, code, message = 401, "invalid_token", "Tu sesión no es válida. Inicia sesión de nuevo"


class SessionExpired(ApiError):
    status, code, message = 401, "session_expired", "Tu sesión terminó. Inicia sesión de nuevo"


class NotYourStore(ApiError):
    status, code, message = 403, "not_your_store", "Solo puedes ver el conteo de tu tienda"


class InvalidPhotoKind(ApiError):
    status, code, message = 400, "invalid_photo_kind", "La foto debe ser «Con envoltorio», «Sin envoltorio», «Destapada» o «Código de barras»"


class InvalidSkipReason(ApiError):
    status, code, message = 400, "invalid_skip_reason", "Elige «No es necesario» o «No encontré»"


class NotAnImage(ApiError):
    status, code, message = 400, "not_an_image", "El archivo no es una imagen"


class PhotoTooLarge(ApiError):
    status, code, message = 400, "photo_too_large", "La foto pesa más de 15 MB"


class ProductNotFound(ApiError):
    status, code, message = 404, "product_not_found", "Ese producto no existe"


class ProductSetNotFound(ApiError):
    status, code, message = 404, "product_set_not_found", "Ese conjunto no existe"


class UploadNotFound(ApiError):
    status, code, message = 404, "upload_not_found", "La foto no llegó. Intenta subirla de nuevo"


class InvalidPhotoKey(ApiError):
    status, code, message = 400, "invalid_photo_key", "La referencia de la foto no es válida"


class PhotoNotFound(ApiError):
    status, code, message = 404, "photo_not_found", "Ese producto no tiene esa foto"


class InvalidBarcode(ApiError):
    status, code, message = 400, "invalid_barcode", "Ese código no es válido"


class CountNotFound(ApiError):
    status, code, message = 404, "count_not_found", "Esa tienda no ha enviado el conteo de ese día"


class InvalidCount(ApiError):
    status, code, message = 400, "invalid_count", "El conteo no es válido"


class InvalidRequest(ApiError):
    status, code, message = 400, "invalid_request", "La petición no es válida"


class RouteNotFound(ApiError):
    status, code, message = 404, "route_not_found", "Esa ruta no existe"
