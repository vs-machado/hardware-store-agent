export const maxQuestionLength = 2000;

const errorMessages = {
  403: "Sua conta não tem acesso ao chat.",
  422: "Não foi possível enviar esta pergunta. Revise o texto e tente de novo.",
  503: "O chat está temporariamente indisponível. Tente novamente.",
};

export async function askChat(question, history, authorization) {
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(authorization && { Authorization: authorization }),
      },
      body: JSON.stringify({ question, history }),
    });
    if (response.status === 401) {
      return {
        status: "unauthorized",
        message: authorization ? "Usuário ou senha inválidos." : null,
      };
    }
    if (!response.ok) {
      return {
        status: "error",
        message: errorMessages[response.status] ?? errorMessages[503],
        retryable: ![403, 422].includes(response.status),
      };
    }
    return { status: "answered", ...(await response.json()) };
  } catch {
    return {
      status: "error",
      message: "Não foi possível consultar o estoque. Tente novamente.",
      retryable: true,
    };
  }
}
