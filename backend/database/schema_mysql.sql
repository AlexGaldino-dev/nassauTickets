-- Gerado a partir dos modelos (MySQL 8.0). Alternativa às migrations Alembic.
CREATE DATABASE IF NOT EXISTS lab_atendimento CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE lab_atendimento;

CREATE TABLE estado_fila (
	data_ref DATE NOT NULL, 
	proximo_slot VARCHAR(6) NOT NULL, 
	PRIMARY KEY (data_ref)
);

CREATE TABLE guiches (
	numero INTEGER NOT NULL, 
	ativo BOOL NOT NULL, 
	PRIMARY KEY (numero)
);

CREATE TABLE usuarios (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	nome VARCHAR(120) NOT NULL, 
	login VARCHAR(50) NOT NULL, 
	senha_hash VARCHAR(255) NOT NULL, 
	perfil VARCHAR(20) NOT NULL, 
	ativo BOOL NOT NULL, 
	criado_em DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_usuarios_perfil CHECK (perfil IN ('ATENDENTE','GESTOR')), 
	UNIQUE (login)
);

CREATE TABLE log_acesso (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	usuario_id INTEGER NOT NULL, 
	metodo VARCHAR(8) NOT NULL, 
	rota VARCHAR(200) NOT NULL, 
	status_http INTEGER NOT NULL, 
	ip_mascarado VARCHAR(45), 
	em DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(usuario_id) REFERENCES usuarios (id)
);

CREATE INDEX ix_log_acesso_usuario_id ON log_acesso (usuario_id);
CREATE TABLE senhas (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	data_ref DATE NOT NULL, 
	tipo VARCHAR(2) NOT NULL, 
	sequencia INTEGER NOT NULL, 
	numero VARCHAR(16) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	emitida_em DATETIME NOT NULL, 
	atendente_id INTEGER, 
	guiche_numero INTEGER, 
	primeira_chamada_em DATETIME, 
	segunda_chamada_em DATETIME, 
	inicio_atendimento_em DATETIME, 
	fim_atendimento_em DATETIME, 
	tm_simulado_seg INTEGER, 
	abandono_simulado BOOL NOT NULL, 
	descartada_em DATETIME, 
	motivo_descarte VARCHAR(30), 
	PRIMARY KEY (id), 
	CONSTRAINT uq_senha_dia_tipo_seq UNIQUE (data_ref, tipo, sequencia), 
	CONSTRAINT ck_senhas_tipo CHECK (tipo IN ('SP','SG','SE')), 
	CONSTRAINT ck_senhas_status CHECK (status IN ('EMITIDA','AGUARDANDO','CHAMADA','CHAMADA_NOVAMENTE','EM_ATENDIMENTO','ATENDIDA','NAO_COMPARECEU')), 
	UNIQUE (numero), 
	FOREIGN KEY(atendente_id) REFERENCES usuarios (id), 
	FOREIGN KEY(guiche_numero) REFERENCES guiches (numero)
);

CREATE INDEX ix_senhas_atendente_status ON senhas (atendente_id, status);
CREATE INDEX ix_senhas_fila ON senhas (data_ref, status, tipo, sequencia);
CREATE TABLE chamadas (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	senha_id INTEGER NOT NULL, 
	atendente_id INTEGER NOT NULL, 
	guiche_numero INTEGER NOT NULL, 
	ordem SMALLINT NOT NULL, 
	chamada_em DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_chamada_senha_ordem UNIQUE (senha_id, ordem), 
	FOREIGN KEY(senha_id) REFERENCES senhas (id), 
	FOREIGN KEY(atendente_id) REFERENCES usuarios (id), 
	FOREIGN KEY(guiche_numero) REFERENCES guiches (numero)
);

CREATE INDEX ix_chamadas_em ON chamadas (chamada_em);
CREATE TABLE historico_status (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	senha_id INTEGER NOT NULL, 
	de VARCHAR(20), 
	para VARCHAR(20) NOT NULL, 
	em DATETIME NOT NULL, 
	usuario_id INTEGER, 
	PRIMARY KEY (id), 
	FOREIGN KEY(senha_id) REFERENCES senhas (id), 
	FOREIGN KEY(usuario_id) REFERENCES usuarios (id)
);

CREATE INDEX ix_historico_status_senha_id ON historico_status (senha_id);
