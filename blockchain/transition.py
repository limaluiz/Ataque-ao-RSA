"""
A transação é a ação principal do sistema de blockchain.
Ela representa a transferência de um valor de um remetente para um destinatário.

Uma transação armazena um conjunto de informações:
    - chave pública do remetente (de_n, de_e), da qual se deriva o endereço dele
    - endereço do destinatário (para)
    - valor transferido (valor)
    - contador de transações do remetente (contador)
    - assinatura do payload (assinatura)

Para que uma transação seja validada, é necessário que ela seja assinada: o método payload()
serializa os campos da transação em bytes, e o método assinar() assina esses bytes por meio do Esquema.
Ademais, a função id() calcula um hash SHA-256 do payload() e da assinatura, que identifica a transação.

Por fim, temos os métodos de verificação:
    - validar_formato(): verifica a estrutura da transação (tipos e tamanhos).
    - verificar(): verifica a assinatura da transação mediante a classe Esquema.

"""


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
    # Assinatura serializada como em rsa.serializar_assinatura:
    # big-endian, com exatamente o número de bytes de n.
    assinatura: bytes | None = None

    def tamanho_assinatura(self) -> int:
        """
        Número de bytes de n, que é o tamanho fixo da assinatura serializada.
        """
        return (self.de_n.bit_length() + 7) // 8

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

        if self.assinatura is not None:
            if not isinstance(self.assinatura, bytes):
                return False

            # Tamanho fixo: cada inteiro tem uma única serialização
            # (sem variantes com zeros à esquerda).
            if len(self.assinatura) != self.tamanho_assinatura():
                return False

            # Representante canônico da classe de s em Z_n: 0 <= s < n.
            # Sem isso, s, s + n, s + 2n, ... verificariam todos,
            # gerando ids diferentes para a mesma transação.
            s = int.from_bytes(self.assinatura, utils.BYTEORDER)
            if not 0 <= s < self.de_n:
                return False

        return True

    def payload(self) -> bytes:
        """
        Serializa os campos da classe retornando uma sequência de bytes única.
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
