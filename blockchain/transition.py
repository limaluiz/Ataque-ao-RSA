from dataclasses import dataclass
import utils
import json
import rsa


@dataclass()
class Tx:
    de_n: int
    de_e: int
    para: bytes
    valor: int
    contador: int
    assinatura: int | None = None

    def validar_formato(self) -> bool:
        """
        Verifica as propriedades estruturais da transação.
        """

        if type(self.de_n) is not int or self.de_n <= 0:
            return False

        if type(self.de_e) is not int or self.de_e <= 0:
            return False

        if not isinstance(self.para, bytes):
            return False

        if len(self.para) != utils.STAND_LENGTH:
            return False

        if type(self.valor) is not int or self.valor <= 0:
            return False

        if type(self.contador) is not int or self.contador < 0:
            return False

        if self.assinatura is not None and not isinstance(
            self.assinatura, bytes
        ):
            return False

        return True

    def payload(self) -> bytes:
        """
        Serializa liza os campos da classe retornando uma sequencia de bytes únicas.
        *Campos utilizados*
        - de_n
        - de_e
        - para
        - valor
        - contador
        """
        campos = {
            'de_n': self.de_n,
            'de_e': self.de_e,
            'para': self.para.hex(),
            'valor': self.valor,
            'contador': self.contador,
        }

        return json.dumps(campos, sort_keys=True, separators=(',', ':')).encode()

    def id(self) -> bytes:
        """
        Calcula um identificador único para a transação assinada, aplicando hash sobre o conteúdo.
        """
        fields = {
            'payload': self.payload().hex(),
            'assinatura': (self.assinatura.hex()
                           if self.assinatura is not None
                           else None)

        }

        data = json.dumps(fields, sort_keys=True, separators=(',', ':')).encode("utf-8")
        return utils.hash_sha256(data)

    def assinar(self, chave: rsa.Chave, esquema: rsa.Esquema) -> None:
        self.assinatura = esquema.assinar(self.payload(), chave)

    def verificar(self, esquema: rsa.Esquema) -> bool:
        if not self.validar_formato():
            return False

        if self.assinatura is None:
            return False

        return esquema.verificar(
            self.payload(),
            self.assinatura,
            self.de_n,
            self.de_e
        )


