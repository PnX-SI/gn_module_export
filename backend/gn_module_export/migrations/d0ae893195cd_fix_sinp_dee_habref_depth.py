"""Fix codeHabRef, versionRef and profondeurMoyenne in SINP DEE view (see #254)

Revision ID: d0ae893195cd
Revises: cbcf99cdb9a8
Create Date: 2026-12-01 10:59:30

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "d0ae893195cd"
down_revision = "cbcf99cdb9a8"
branch_labels = None
depends_on = None


def view_sql(version_ref, profondeur_moyenne):
    # columns are renamed beforehand so that CREATE OR REPLACE keeps comments and grants
    return f"""
        CREATE OR REPLACE VIEW gn_exports.v_synthese_sinp_dee AS
            WITH actors AS (
                SELECT td.id_dataset,
                    td.id_acquisition_framework,
                    td.unique_dataset_id,
                    td.dataset_name,
                    td.id_nomenclature_data_origin,
                    string_agg(DISTINCT bo.nom_organisme::text, ' | '::text) AS organisms_list
                FROM gn_meta.t_datasets AS td
                    LEFT JOIN gn_meta.cor_dataset_actor AS cda
                        ON (
                            cda.id_dataset = td.id_dataset
                            AND cda.id_nomenclature_actor_role = ref_nomenclatures.get_id_nomenclature('ROLE_ACTEUR', '1')
                        )
                    LEFT JOIN utilisateurs.bib_organismes AS bo
                        ON bo.id_organisme = cda.id_organism
                GROUP BY td.id_dataset
            ),
            areas AS (
                SELECT bat.id_type,
                    bat.type_code,
                    bat.ref_version,
                    la.id_area,
                    la.area_code,
                    la.area_name
                FROM ref_geo.bib_areas_types AS bat
                    JOIN ref_geo.l_areas AS la ON bat.id_type = la.id_type
                WHERE bat.type_code::text = ANY (ARRAY['DEP'::character varying, 'COM'::character varying, 'M10'::character varying]::text[])
            )
            SELECT s.id_synthese AS "ID_synthese",
                s.entity_source_pk_value AS "idOrigine",
                s.unique_id_sinp AS "idSINPOccTax",
                s.unique_id_sinp_grp AS "idSINPRegroupement",
                actors.unique_dataset_id AS "idSINPJdd",
                s.date_min::date AS "dateDebut",
                s.date_min::time without time zone AS "heureDebut",
                s.date_max::date AS "dateFin",
                s.date_max::time without time zone AS "heureFin",
                t.cd_nom AS "cdNom",
                t.cd_ref AS "cdRef",
                h.cd_hab AS "codeHabRef",
                h.lb_code AS "codeHabitat",
                {version_ref} AS "versionRef",
                actors.organisms_list AS "organismeGestionnaireDonnee",
                a.jname ->> 'DEP'::text AS "nomDepartement",
                a.jcode ->> 'DEP'::text AS "codeDepartement",
                a.jversion ->> 'DEP'::text AS "anneeRefDepartement",
                a.jname ->> 'COM'::text AS "nomCommune",
                a.jcode ->> 'COM'::text AS "codeCommune",
                a.jversion ->> 'COM'::text AS "anneeRefCommune",
                a.jcode ->> 'M10'::text AS "codeMaille",
                s.nom_cite AS "nomCite",
                s.count_min AS "denombrementMin",
                s.count_max AS "denombrementMax",
                s.altitude_min AS "altitudeMin",
                s.altitude_max AS "altitudeMax",
                (s.altitude_min + s.altitude_max) / 2 AS "altitudeMoyenne",
                s.depth_min AS "profondeurMin",
                s.depth_max AS "profondeurMax",
                {profondeur_moyenne} AS "profondeurMoyenne",
                s.observers AS observateur,
                s.determiner AS determinateur,
                s.digital_proof AS "uRLPreuveNumerique",
                s.non_digital_proof AS "preuveNonNumerique",
                s.the_geom_4326 AS geometrie,
                s."precision" AS "precisionGeometrie",
                s.place_name AS "nomLieu",
                s.comment_context AS commentaire,
                s.comment_description AS "obsDescription",
                s.meta_create_date AS "dateDetermination",
                s.meta_update_date AS "dEEDateTransformation",
                COALESCE(s.meta_update_date, s.meta_create_date) AS "dEEDateDerniereModification",
                s.reference_biblio AS "referenceBiblio",
                s.meta_update_date AS "sensiDateAttribution",
                n1.label_default AS "natureObjetGeo",
                n2.label_default AS "methodeRegroupement",
                n4.label_default AS "obsTechnique",
                n5.label_default AS "occStatutBiologique",
                n6.label_default AS "occEtatBiologique",
                n7.label_default AS "occNaturalite",
                n8.label_default AS "preuveExistante",
                n9.label_default AS "diffusionNiveauPrecision",
                n10.label_default AS "occStadeDeVie",
                n11.label_default AS "occSexe",
                n12.label_default AS "objetDenombrement",
                n13.label_default AS "typeDenombrement",
                n14.label_default AS "sensiNiveau",
                n15.label_default AS "statutObservation",
                n16.label_default AS "dEEFloutage",
                n17.label_default AS "statutSource",
                n19.label_default AS "occMethodeDetermination",
                n20.label_default AS "occComportement",
                n21.label_default AS "dSPublique"
            FROM gn_synthese.synthese AS s
                JOIN taxonomie.taxref AS t ON t.cd_nom = s.cd_nom
                LEFT JOIN LATERAL (
                    SELECT
                        d.id_synthese,
                        json_object_agg(d.type_code, d.o_name) AS jname,
                        json_object_agg(d.type_code, d.o_code) AS jcode,
                        json_object_agg(d.type_code, d.ref_version) AS jversion
                    FROM (
                        SELECT cas.id_synthese,
                            ta.type_code,
                            string_agg(ta.area_name::text, '|'::text) AS o_name,
                            string_agg(ta.area_code::text, '|'::text) AS o_code,
                            string_agg(ta.ref_version::character varying::text, '|'::text) AS ref_version
                        FROM gn_synthese.cor_area_synthese AS cas
                            JOIN areas AS ta ON ta.id_area = cas.id_area
                        WHERE cas.id_synthese = s.id_synthese
                        GROUP BY cas.id_synthese, ta.type_code
                    ) AS d
                    GROUP BY d.id_synthese
                ) AS a ON TRUE
                LEFT JOIN actors ON actors.id_dataset = s.id_dataset
                LEFT JOIN ref_habitats.habref AS h ON h.cd_hab = s.cd_hab
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n1 ON s.id_nomenclature_geo_object_nature = n1.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n2 ON s.id_nomenclature_grp_typ = n2.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n4 ON s.id_nomenclature_obs_technique = n4.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n5 ON s.id_nomenclature_bio_status = n5.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n6 ON s.id_nomenclature_bio_condition = n6.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n7 ON s.id_nomenclature_naturalness = n7.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n8 ON s.id_nomenclature_exist_proof = n8.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n9 ON s.id_nomenclature_diffusion_level = n9.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n10 ON s.id_nomenclature_life_stage = n10.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n11 ON s.id_nomenclature_sex = n11.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n12 ON s.id_nomenclature_obj_count = n12.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n13 ON s.id_nomenclature_type_count = n13.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n14 ON s.id_nomenclature_sensitivity = n14.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n15 ON s.id_nomenclature_observation_status = n15.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n16 ON s.id_nomenclature_blurring = n16.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n17 ON s.id_nomenclature_source_status = n17.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n18 ON s.id_nomenclature_info_geo_type = n18.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n19 ON s.id_nomenclature_determination_method = n19.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n20 ON s.id_nomenclature_behaviour = n20.id_nomenclature
                LEFT JOIN ref_nomenclatures.t_nomenclatures AS n21 ON actors.id_nomenclature_data_origin = n21.id_nomenclature ;
    """


def upgrade():
    op.execute("""
        ALTER VIEW gn_exports.v_synthese_sinp_dee RENAME COLUMN "codeHabRef" TO "cdRef" ;
        ALTER VIEW gn_exports.v_synthese_sinp_dee RENAME COLUMN habitat TO "codeHabRef" ;
        """)
    op.execute(
        view_sql(
            version_ref="CASE WHEN h.cd_hab IS NOT NULL THEN 'Habref 5.0 2019'::text END",
            profondeur_moyenne="(s.depth_min + s.depth_max) / 2",
        )
    )
    op.execute("""
        COMMENT ON COLUMN gn_exports.v_synthese_sinp_dee."codeHabRef" IS 'Identifiant Habref de l''habitat dans lequel le taxon a été observé';
        """)


def downgrade():
    op.execute(
        view_sql(
            version_ref="'Habref 5.0 2019'::text",
            profondeur_moyenne="(s.depth_max - s.depth_min) / 2",
        )
    )
    op.execute("""
        ALTER VIEW gn_exports.v_synthese_sinp_dee RENAME COLUMN "codeHabRef" TO habitat ;
        ALTER VIEW gn_exports.v_synthese_sinp_dee RENAME COLUMN "cdRef" TO "codeHabRef" ;
        COMMENT ON COLUMN gn_exports.v_synthese_sinp_dee.habitat IS 'Habitat dans lequel le taxon a été observé';
        """)
